"""/roue, coffres sauvages et « Double ou rien » (sans base : faux portefeuille de test_economy)."""
import asyncio
import random
from types import SimpleNamespace

from cogs.economy.chest import ChestView
from cogs.economy.prizes import WHEEL, chest_coins, give_item, wheel_coins, wheel_labels
from services.images.wheel_image import POINTER, final_turn, wheel_gif
from services.economy import pay_back, reward_game, settle_bet
from test_economy import OPTIONS, Wallets, fake_bot

MEMBER = SimpleNamespace(id=1, mention="<@1>", guild=SimpleNamespace(id=1))


def test_wheel_animation_stops_on_the_prize():
    assert sum(chance for *_, chance in WHEEL) == 100
    step = 360 / len(WHEEL)
    for target in range(len(WHEEL)):  # la case sous la flèche est bien celle du lot
        for _ in range(20):
            assert int(((POINTER - final_turn(target, len(WHEEL))) % 360) // step) == target
    labels = wheel_labels(OPTIONS, "fr")
    assert labels[0] == ["50", "pièces"] and labels[7] == ["2 000", "JACKPOT"] and labels[3] == ["BOUCLIER"]
    gif, still = wheel_gif(labels, 2)
    assert gif.getvalue()[:3] == b"GIF" and still.getvalue()[:4] == b"\x89PNG"
    assert wheel_coins("coins_big", OPTIONS) == 2 * OPTIONS["wheelCoins"]
    assert wheel_coins("jackpot", OPTIONS) == OPTIONS["wheelJackpot"] and wheel_coins("shield", OPTIONS) == 0


def test_chest_coins_stay_between_half_and_double():
    random.seed(1)
    amounts = {chest_coins(OPTIONS) for _ in range(500)}
    assert min(amounts) >= OPTIONS["chestCoins"] // 2 and max(amounts) <= OPTIONS["chestCoins"] * 2


def test_double_or_nothing_doubles_the_next_win_only():
    async def scenario():
        wallets = Wallets(u1=0)
        wallets.doubles = 1
        bot = fake_bot(wallets)
        assert (await reward_game(bot, MEMBER, "rpsWin"))[0] == 2 * OPTIONS["rpsWin"]  # charge utilisée
        assert (await reward_game(bot, MEMBER, "rpsWin"))[0] == OPTIONS["rpsWin"]
        assert wallets.balances[1] == 3 * OPTIONS["rpsWin"]

        wallets.doubles, wallets.balances[1] = 1, 0
        assert "Double ou rien" not in await settle_bet(bot, 1, 1, 50, "lose", OPTIONS, "fr")  # perdu : gardée
        text = await settle_bet(bot, 1, 1, 50, "win", OPTIONS, "fr")
        assert "Double ou rien" in text and wallets.balances[1] == 150 and wallets.doubles == 0

        wallets.doubles, wallets.balances[1] = 1, 0
        await pay_back(bot, 1, 1, 100, 100, OPTIONS, "fr")  # égalité : pas de bénéfice, charge gardée
        assert wallets.doubles == 1
        await pay_back(bot, 1, 1, 100, 250, OPTIONS, "fr")  # bénéfice 150 doublé
        assert wallets.balances[1] == 100 + 250 + 150 and wallets.doubles == 0
    asyncio.run(scenario())


def test_prizes_and_chest_first_click_wins():
    async def scenario():
        wallets, given = Wallets(u1=0, u2=0), {}

        async def add_spins(_guild, user, count):
            given[user] = given.get(user, 0) + count
            return given[user]
        wallets.add_spins = add_spins
        bot = fake_bot(wallets)
        bot.get_cog = lambda _name: None
        assert await give_item(bot, None, MEMBER, "gacha", "fr") is None  # pas de gacha : des pièces à la place
        assert "1" in await give_item(bot, None, MEMBER, "spin", "fr")

        log = []

        def clicker(user_id):
            async def send_message(*args, **kwargs):
                log.append(("late", kwargs))

            async def defer():
                pass

            async def edit(**kwargs):
                log.append(("opened", kwargs))
            user = SimpleNamespace(id=user_id, mention=f"<@{user_id}>", guild=MEMBER.guild)
            return SimpleNamespace(user=user, response=SimpleNamespace(send_message=send_message, defer=defer),
                                   edit_original_response=edit)

        view = ChestView(bot, {**OPTIONS, "chestItemChance": 0}, "fr")
        await view.open(clicker(1))
        await view.open(clicker(2))
        assert wallets.balances[1] > 0 and wallets.balances[2] == 0
        assert [kind for kind, _ in log] == ["opened", "late"] and log[1][1]["ephemeral"] is True
    asyncio.run(scenario())
