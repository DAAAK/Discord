"""Rang XP (base PostgreSQL JETABLE) : un seul n°1, et un membre sans XP n'est jamais n°1."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 777


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


def test_rank_matches_leaderboard_and_has_a_single_first():
    async def scenario():
        db = await _fresh_database()
        try:
            # Personne n'a encore d'XP : le membre absent de la table est classé après tout le monde
            assert await db.get_user_rank(G, 42) == 1
            await db.set_user_xp(G, 10, "a", 500)
            await db.set_user_xp(G, 20, "b", 500)  # égalité avec 10
            await db.set_user_xp(G, 30, "c", 90)
            await db.ensure_members(G, [(40, "d")])  # 0 XP

            assert await db.get_user_rank(G, 99) == 5
            ranks = [await db.get_user_rank(G, user) for user in (10, 20, 30, 40)]
            assert ranks == [1, 2, 3, 4]
            assert [row[0] for row in await db.get_leaderboard(G)] == [10, 20, 30, 40]
        finally:
            await db.disconnect()

    asyncio.run(scenario())



def test_reset_one_member_or_whole_server():
    async def scenario():
        db = await _fresh_database()
        try:
            await db.set_user_xp(G, 1, "a", 900)
            await db.set_user_xp(G, 2, "b", 40)
            await db.ensure_members(G, [(3, "c")])  # 0 XP
            await db.set_user_xp(G + 1, 1, "a", 500)  # autre serveur : jamais touché

            assert await db.reset_user_xp(G, 1)
            assert (await db.get_user_xp(G, 1), await db.get_user_level(G, 1)) == (0, 0)
            assert not await db.reset_user_xp(G, 1)  # déjà à zéro
            assert not await db.reset_user_xp(G, 42)  # inconnu

            assert await db.reset_guild_xp(G) == [2]  # seuls ceux qui avaient de l'XP
            assert await db.get_user_xp(G, 2) == 0
            assert await db.get_user_xp(G + 1, 1) == 500
        finally:
            await db.disconnect()

    asyncio.run(scenario())
