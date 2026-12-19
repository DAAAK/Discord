"""Mises et gains des jeux (sans base : un faux portefeuille en mémoire)."""
import asyncio
import random
from types import SimpleNamespace

from cogs.gacha.rarity import BY_KEY, RARITIES, roll_rarity_at_least
from cogs.games.cog import GamesCog
from cogs.games.rps.views.challenge import RPSChallengeView
from services.economy import coins, place_bet, reward_game

OPTIONS = {"currencyName": "pièces", "currencyEmoji": "🪙", "maxBet": 100, "gameWin": 15, "gameDailyCap": 0}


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

    async def earn_game_coins(self, guild, user, amount, _cap):
        await self.add_coins(guild, user, amount)
        return amount


def fake_bot(wallets, enabled=True):
    async def language(_guild):
        return "fr"

    async def is_enabled(_guild, module):
        return enabled or module != "economy"

    async def options(_guild, _module):
        return OPTIONS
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
                                 "gameWin") == (0, None)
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
        alice = SimpleNamespace(id=1, mention="<@1>", guild=SimpleNamespace(id=1))
        bob = SimpleNamespace(id=2, mention="<@2>", guild=SimpleNamespace(id=1))
        view = RPSChallengeView(cog, alice, bob, "rock", bet=30, options=OPTIONS)

        assert "60" in await view.pay_stakes(1, "opponent", "fr")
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
    rolled = {roll_rarity_at_least("rare", rng).key for _ in range(2000)}
    assert "common" not in rolled and rolled == {r.key for r in RARITIES if r is not BY_KEY["common"]}
