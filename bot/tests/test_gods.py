"""/dieu : les bonus des Douze dans les gains (faux portefeuille de test_economy), le choix en base
(base PostgreSQL JETABLE), et Rubilax."""
import asyncio
import os
import random

import pytest

from database import Database
from services.bets import pay_back, settle_bet
from services.economy import reward_game
from services.gods import GODS, god_bonus, option_key, with_bonus
from services.rubilax import called_line, failure_quip

from test_economy import OPTIONS, Wallets, fake_bot


def member(user_id):
    from types import SimpleNamespace
    return SimpleNamespace(id=user_id, guild=SimpleNamespace(id=1))


def test_every_god_has_a_power_and_a_default_bonus():
    from services.permissions import default_options
    options = default_options("krosmoz", "fr")
    assert len(GODS) == 12 and len({god.power for god in GODS}) == 12
    assert all(options[option_key(god.key)] > 0 for god in GODS)


def test_a_god_only_helps_its_own_disciples():
    async def scenario():
        wallets = Wallets()
        wallets.gods = {1: "cra", 2: "iop"}
        bot = fake_bot(wallets)
        assert await god_bonus(bot, 1, 1, "quiz") == 20 and await god_bonus(bot, 1, 2, "quiz") == 0
        assert await with_bonus(bot, 1, 3, "quiz", 100) == 100  # pas de dieu
        gained, _ = await reward_game(bot, member(1), "quizWin")  # Crâ : +20 % aux quiz
        assert gained == OPTIONS["quizWin"] * 120 // 100
        gained, _ = await reward_game(bot, member(2), "quizWin")  # Iop n'aide pas aux quiz
        assert gained == OPTIONS["quizWin"]
    asyncio.run(scenario())


def test_ecaflip_iop_and_sacrieur_on_bets():
    async def scenario():
        wallets = Wallets()
        wallets.gods = {1: "ecaflip", 2: "sacrieur", 3: "iop"}
        bot = fake_bot(wallets)
        line = await pay_back(bot, 1, 1, 100, 200, OPTIONS, "fr")  # +100 de bénéfice, Ecaflip +10 %
        assert wallets.balances[1] == 210 and "Ecaflip" in line
        line = await settle_bet(bot, 1, 2, 100, "lose", OPTIONS, "fr")  # Sacrieur rend 15 %
        assert wallets.balances[2] == 15 and "Sacrieur" in line
        await settle_bet(bot, 1, 3, 100, "win", OPTIONS, "fr")  # casino : pas Iop
        assert wallets.balances[3] == 200
        await settle_bet(bot, 1, 3, 100, "win", OPTIONS, "fr", power="rps")  # pierre-feuille-ciseaux : Iop +20 %
        assert wallets.balances[3] == 420
    asyncio.run(scenario())


def test_rubilax_lines():
    async def scenario():
        bot = fake_bot(Wallets())
        assert await failure_quip(bot, 1, "fr") == ""  # chance à 0 dans les tests
        options = bot.guild_settings.options

        async def always(guild, module):
            return {**await options(guild, module), "rubilaxChance": 100}
        bot.guild_settings.options = always
        assert "Rubilax" in await failure_quip(bot, 1, "en")
    asyncio.run(scenario())
    random.seed(1)
    assert called_line("fr").startswith("🗡️ **Rubilax**")


URL = os.getenv("TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
def test_choosing_a_god_then_waiting_before_changing():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM GodFollowers")
            assert await db.get_god(5, 1) is None
            assert await db.choose_god(5, 1, "iop", 7) is None  # premier choix : libre
            assert await db.choose_god(5, 1, "iop", 7) is None  # le même dieu : rien ne change
            assert await db.choose_god(5, 1, "cra", 7) is not None  # trop tôt pour changer
            assert (await db.get_god(5, 1))[0] == "iop"
            async with db.pool.acquire() as connection:
                await connection.execute("UPDATE GodFollowers SET ChosenAt = NOW() - INTERVAL '8 days'")
            assert await db.choose_god(5, 1, "cra", 7) is None
            await db.choose_god(5, 2, "cra", 7)
            assert await db.god_counts(5) == {"cra": 2}
        finally:
            await db.disconnect()
    asyncio.run(scenario())
