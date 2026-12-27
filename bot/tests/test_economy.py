"""Mises et gains des jeux (sans base : un faux portefeuille en mémoire)."""
import asyncio
import random
from types import SimpleNamespace

from cogs.gacha.rarity import BY_KEY, RARITIES, roll_rarity_at_least
from cogs.economy.custom import clean_crime, parse_color
from cogs.economy.describe import describe
from cogs.games.cog import GamesCog
from cogs.games.rps.views.challenge import RPSChallengeView
from services.economy import coins, place_bet, reward_game
from services.permissions.catalog import default_options

OPTIONS = {**default_options("economy", "fr"), "maxBet": 100, "gameDailyCap": 0}  # réglages de shared/modules.json


class Wallets:
    def __init__(self, **balances):
        self.balances = {int(user[1:]): amount for user, amount in balances.items()}

    async def get_balance(self, _guild, user):
        return self.balances.get(user, 0)

    async def add_coins(self, _guild, user, amount):
        self.balances[user] = self.balances.get(user, 0) + amount
        return self.balances[user]

    async def take_coins(self, _guild, user, amount):
        if self.balances.get(user, 0) < amount:
            return None
        self.balances[user] -= amount
        return self.balances[user]

    boost = 100

    async def earn_game_coins(self, guild, user, amount, cap):
        self.last_cap = cap
        await self.add_coins(guild, user, amount)
        return amount

    async def get_coin_multiplier(self, _guild, _user):
        return self.boost

    gods: dict = {}  # /dieu : {membre: dieu}

    async def get_god(self, _guild, user):
        return (self.gods[user], None) if user in self.gods else None

    xp: dict = {}
    doubles = 0  # charges « Double ou rien »
    rewards: list = []  # historique de /inventory

    async def log_reward(self, _guild, user, source, text):
        self.rewards = [*self.rewards, (user, source, text)]

    async def use_double_win(self, _guild, _user):
        if self.doubles <= 0:
            return False
        self.doubles -= 1
        return True

    async def cap_game_xp(self, _guild, _user, amount, cap):
        return amount if cap <= 0 else min(amount, cap)

    async def add_xp(self, _guild, user, _name, amount):
        self.xp = {**self.xp, user: self.xp.get(user, 0) + amount}
        return False, 1, self.xp[user]


def fake_bot(wallets, enabled=True):
    async def language(_guild):
        return "fr"

    async def is_enabled(_guild, module):
        return enabled or module != "economy"

    async def options(_guild, module):
        if module == "krosmoz":  # Rubilax ne commente pas les tests (hasard)
            return {**default_options(module, "fr"), "rubilaxChance": 0}
        return OPTIONS if module == "economy" else default_options(module, "fr")
    return SimpleNamespace(database=wallets, guild_settings=SimpleNamespace(
        language=language, is_enabled=is_enabled, options=options))


def interaction(user_id, log):
    async def send_message(*args, **kwargs):
        log.append((args, kwargs))

    async def original_response():
        return None
    return SimpleNamespace(user=SimpleNamespace(id=user_id, mention=f"<@{user_id}>"), guild_id=1,
                           response=SimpleNamespace(send_message=send_message), original_response=original_response)


def test_bet_is_refused_when_too_high_too_poor_or_disabled():
    async def scenario():
        wallets, log = Wallets(u1=50), []
        assert await place_bet(fake_bot(wallets), interaction(1, log), 500) is None  # au-dessus de maxBet
        assert await place_bet(fake_bot(wallets), interaction(1, log), 80) is None  # pas assez
        assert await place_bet(fake_bot(wallets, enabled=False), interaction(1, log), 10) is None
        assert all(entry[1]["ephemeral"] for entry in log) and wallets.balances[1] == 50
        assert await place_bet(fake_bot(wallets), interaction(1, log), 500, capped=False) is None
        assert await place_bet(fake_bot(wallets), interaction(1, log), 30) == OPTIONS
        assert wallets.balances[1] == 20
        assert await reward_game(fake_bot(wallets, enabled=False), SimpleNamespace(id=1, guild=SimpleNamespace(id=1)),
                                 "rpsWin") == (0, None)
    asyncio.run(scenario())


def test_coinflip_bet_is_doubled_or_lost():
    async def scenario():
        for seed in range(6):
            random.seed(seed)
            wallets, log = Wallets(u1=100), []
            cog = GamesCog(fake_bot(wallets))
            choice = SimpleNamespace(value="pile", name="🪙 Pile")
            await cog.coinflip.callback(cog, interaction(1, log), choix=choice, mise=40)
            description = log[-1][1]["embed"].description
            assert wallets.balances[1] == (140 if "**Pile !**" in description else 60)
    asyncio.run(scenario())


def test_duel_winner_takes_both_bets_and_timeout_refunds():
    async def scenario():
        wallets = Wallets(u1=0, u2=0)  # les deux mises (30 chacun) sont déjà retirées
        cog = SimpleNamespace(bot=fake_bot(wallets))
        alice = SimpleNamespace(id=1, mention="<@1>", display_name="alice", guild=SimpleNamespace(id=1))
        bob = SimpleNamespace(id=2, mention="<@2>", display_name="bob", guild=SimpleNamespace(id=1))
        view = RPSChallengeView(cog, alice, bob, "rock", bet=30, options=OPTIONS)

        result = await view.pay_stakes(1, "opponent", "fr")
        assert "60" in result and "+10 XP" in result and wallets.xp == {2: 10}  # rpsXp, même avec mise
        assert wallets.balances == {1: 0, 2: 60}
        await view.pay_stakes(1, "draw", "fr")
        assert wallets.balances == {1: 30, 2: 90}
        await view.refund_challenger()
        assert wallets.balances[1] == 60

        free = RPSChallengeView(cog, alice, bob, "rock")  # sans mise : gain de victoire
        assert coins(15, OPTIONS) in await free.pay_stakes(1, "challenger", "fr")
        assert wallets.balances[1] == 75
    asyncio.run(scenario())


def test_premium_roll_is_never_common():
    rng = random.Random(3)
    rolled = {roll_rarity_at_least("rare", rng=rng).key for _ in range(2000)}
    assert "common" not in rolled and rolled == {r.key for r in RARITIES if r is not BY_KEY["common"]}


def test_color_and_crime_inputs_are_checked():
    assert parse_color("#ff8800") == 0xFF8800 and parse_color("FF8800") == 0xFF8800
    assert parse_color("#000000") == 0x010101  # noir pur = « pas de couleur » pour Discord
    assert parse_color("orange") is None and parse_color("#ff88") is None
    assert clean_crime("  vol   de\ncookies ") == "vol de cookies"
    assert clean_crime(" ") is None and clean_crime("x" * 61) is None


def test_every_item_kind_is_described():
    base = {"roleid": 5, "durationhours": 24, "amount": 200, "rarity": "epic", "emoji": "👑"}
    texts = {kind: describe({**base, "kind": kind}, "fr") for kind in
             ("xp_boost", "xp_pack", "gacha", "streak_shield", "color", "crime", "mystery_box", "gacha_pack",
              "coin_boost", "daily_double", "badge", "golden_poster", "wheel_spin", "double_win")}
    assert texts["xp_boost"] == "⚡ XP ×2 pendant 24 h"
    assert "Épique" in texts["gacha"] and "200" in texts["wheel_spin"]
    assert not any(text.startswith("economy.") for text in texts.values())


def test_purchase_gives_the_item_or_refunds_it():
    from cogs.economy.purchase import buy_item

    async def scenario():
        log, refunded, crimes = [], [], {}
        items = [{"id": 1, "kind": "crime", "name": "Crime", "price": 50, "roleid": None, "durationhours": None,
                  "amount": None, "rarity": None, "stock": None, "description": ""},
                 {"id": 2, "kind": "color", "name": "Couleur", "price": 80, "roleid": None, "durationhours": None,
                  "amount": None, "rarity": None, "stock": None, "description": ""}]

        class Database(Wallets):
            async def get_shop_items(self, _guild):
                return items

            async def buy_shop_item(self, guild, user, item_id):
                item = next(i for i in items if i["id"] == item_id)
                return item, await self.take_coins(guild, user, item["price"]), item_id

            async def refund_shop_purchase(self, purchase):
                refunded.append(purchase)

            async def set_crime(self, _guild, user, crime):
                crimes[user] = crime

            async def get_perks(self, _guild, _user):
                return {"colorroleid": None}

        async def channel_for(*_):
            return None

        async def create_role(*_args, **_kwargs):
            raise discord.Forbidden(SimpleNamespace(status=403, reason="no"), "no")

        bot = fake_bot(Database(u1=200))
        bot.guild_settings.channel_for = channel_for
        me = SimpleNamespace(guild_permissions=SimpleNamespace(manage_roles=True), top_role=99)
        guild = SimpleNamespace(id=1, me=me, get_role=lambda _id: None, create_role=create_role)
        user = SimpleNamespace(id=1, mention="<@1>", roles=[], guild=guild, display_name="u1")
        inter = interaction(1, log)
        inter.user, inter.guild, inter.channel_id = user, guild, 10
        inter.response.is_done = lambda: bool(log)

        async def followup(*args, **kwargs):
            log.append((args, kwargs))
        inter.followup = SimpleNamespace(send=followup)

        await buy_item(SimpleNamespace(bot=bot), inter, 1, "vol de cookies")
        assert crimes == {1: "vol de cookies"} and "vol de cookies" in log[0][0][0]

        log.clear()
        await buy_item(SimpleNamespace(bot=bot), inter, 2, 0xFF0000)  # Discord refuse le rôle de couleur : remboursé
        assert refunded == [2] and log[-1][1]["ephemeral"] is True

    import discord
    asyncio.run(scenario())


def test_coin_boost_multiplies_game_earnings_and_cap():
    async def scenario():
        wallets = Wallets(u1=0)
        wallets.boost = 200
        member = SimpleNamespace(id=1, guild=SimpleNamespace(id=1))
        options = {**OPTIONS, "gameDailyCap": 300}

        bot = fake_bot(wallets)
        async def economy(_guild, _module):
            return options
        bot.guild_settings.options = economy
        assert (await reward_game(bot, member, "rpsWin"))[0] == 30
        assert wallets.last_cap == 600
    asyncio.run(scenario())


def test_mystery_box_always_gives_something():
    from cogs.economy.context import Purchase
    from cogs.economy.give_more import open_box

    async def scenario():
        wallets = Wallets(u1=0)

        async def add_streak_shield(_guild, _user):
            return 1
        async def add_xp(_guild, _user, _name, xp):
            gains.append(xp)
            return False, 1, xp
        gains = []
        wallets.add_streak_shield, wallets.add_xp = add_streak_shield, add_xp
        bot = fake_bot(wallets)
        bot.get_cog = lambda _name: None  # pas de gacha : le lot devient des pièces
        member = SimpleNamespace(id=1, guild=SimpleNamespace(id=1), display_name="u1")
        for seed in range(40):
            random.seed(seed)
            text = await open_box(Purchase(bot, None, member, {"price": 100}, None, "fr", OPTIONS))
            assert text.startswith("🎁")
        assert wallets.balances[1] > 0 and gains and set(gains) == {50}  # XP : la moitié du prix
    asyncio.run(scenario())


def test_shop_article_suggestions_and_lookup():
    from cogs.economy.shop_pick import find_item, item_choices

    items = [{"id": 1, "name": "VIP", "price": 500}, {"id": 2, "name": "Couleur du pseudo", "price": 80}]

    async def scenario():
        bot = fake_bot(Wallets())

        async def get_shop_items(_guild):
            return items
        bot.database.get_shop_items = get_shop_items
        inter = SimpleNamespace(client=bot, guild_id=1)
        choices = await item_choices(inter, "coul")
        assert [choice.value for choice in choices] == ["2"] and "80" in choices[0].name
        assert len(await item_choices(inter, "")) == 2

    asyncio.run(scenario())
    assert find_item(items, "1")["name"] == "VIP"  # choisi dans les suggestions
    assert find_item(items, " couleur du PSEUDO ")["id"] == 2  # tapé à la main
    assert find_item(items, "dragon") is None
