"""/roue, coffres sauvages et « Double ou rien » (sans base : faux portefeuille de test_economy)."""
import asyncio
import random
from types import SimpleNamespace

from cogs.economy.chest import ChestView
from cogs.economy.prizes import WHEEL, chest_coins, give_item, wheel_coins, wheel_labels
from services.images.wheel_image import POINTER, final_turn, wheel_gif
from services.bets import pay_back, settle_bet
from services.economy import reward_game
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
        tickets = []

        async def add_gacha_tickets(_guild, user, count):
            tickets.append(user)
            return len(tickets)
        wallets.add_gacha_tickets = add_gacha_tickets
        bot.get_cog = lambda _name: object()  # avec le gacha : un lancer /gacha gratuit en réserve
        assert "lancer /gacha gratuit" in await give_item(bot, None, MEMBER, "gacha", "fr") and tickets == [1]
        bot.get_cog = lambda _name: None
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
        assert [(user, source) for user, source, _ in wallets.rewards] == [(1, "chest")]  # noté pour /inventory
    asyncio.run(scenario())


def test_inventory_lists_reserve_boosts_and_history():
    from datetime import datetime, timezone

    from cogs.economy.inventory import InventoryCommand

    async def scenario():
        wallets, sent = Wallets(u1=120), []
        later = datetime(2030, 1, 1, tzinfo=timezone.utc)

        async def get_wallet(_guild, _user):
            return {"balance": 120, "shields": 2, "doubledailies": 0, "spins": 3, "doublewins": 1, "gachatickets": 0}

        async def get_boosts(_guild, _user):
            return {"xp": None, "coins": (200, later)}

        async def get_perks(_guild, _user):
            return {"colorroleid": 5, "crime": None, "goldposter": True}

        async def get_badges(_guild, _user):
            return [{"emoji": "👑", "name": "Roi"}]

        async def get_rewards(_guild, _user):
            return [{"source": "wheel", "text": "**+100 🪙**", "createdat": later}]
        for name, function in dict(get_wallet=get_wallet, get_boosts=get_boosts, get_perks=get_perks,
                                   get_badges=get_badges, get_rewards=get_rewards).items():
            setattr(wallets, name, function)

        async def send_message(**kwargs):
            sent.append(kwargs["embed"])
        user = SimpleNamespace(id=1, display_name="u1", display_avatar=SimpleNamespace(url="https://a/b.png"))
        inter = SimpleNamespace(user=user, guild_id=1, response=SimpleNamespace(send_message=send_message))
        cog = SimpleNamespace(bot=fake_bot(wallets))
        await InventoryCommand.inventory.callback(cog, inter)

        fields = {field.name: field.value for field in sent[0].fields}
        assert "× **2**" in fields["Objets en réserve"] and "× **3**" in fields["Objets en réserve"]
        assert "Double ou rien" in fields["Objets en réserve"] and "/daily" not in fields["Objets en réserve"]
        assert "×2" in fields["Boosts en cours"] and "XP" not in fields["Boosts en cours"]
        assert "<@&5>" in fields["Personnalisation"] and "👑 Roi" in fields["Personnalisation"]
        assert fields["Derniers gains (boutique, cadeaux, roue, coffres)"].startswith("🎡 **+100 🪙**")
    asyncio.run(scenario())


def test_gacha_uses_a_free_roll_during_the_cooldown():
    from datetime import datetime, timezone

    from cogs.gacha.cog import GachaCog

    async def scenario():
        wallets, log, drawn = Wallets(u1=0), [], []
        wallets.tickets = 1

        async def claim_gacha_roll(*_):
            return None, datetime(2030, 1, 1, tzinfo=timezone.utc)  # plus de tirage

        async def use_gacha_ticket(_guild, _user):
            if not wallets.tickets:
                return None
            wallets.tickets -= 1
            return wallets.tickets
        wallets.claim_gacha_roll, wallets.use_gacha_ticket = claim_gacha_roll, use_gacha_ticket
        bot = fake_bot(wallets)
        cog = GachaCog.__new__(GachaCog)
        cog.bot = bot

        async def roll_for_claim(_interaction, rarity, rolls_left):
            drawn.append(rolls_left)
            return True
        cog.roll_for_claim = roll_for_claim

        async def channel_ok(*_args):
            return True

        async def defer(**_):
            log.append("defer")

        async def send_message(*args, **kwargs):
            log.append(("cooldown", kwargs.get("ephemeral")))

        async def followup(*args, **kwargs):
            log.append(("used", args[0]))
        inter = SimpleNamespace(guild_id=1, user=SimpleNamespace(id=1), channel_id=5,
                                response=SimpleNamespace(defer=defer, send_message=send_message),
                                followup=SimpleNamespace(send=followup))
        assert await cog._free_roll(inter, "fr") is True and drawn == [None]  # tiré, délai inchangé
        assert log[0] == "defer" and "Il t'en reste : 0" in log[1][1]
        assert await cog._free_roll(inter, "fr") is False  # plus de lancer gratuit
    asyncio.run(scenario())
