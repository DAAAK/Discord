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


def test_gacha_cooldown_duplicates_and_collection():
    async def scenario():
        db = await _fresh_database()
        try:
            assert await db.claim_gacha_roll(G, 1, 60) is None  # premier tirage : accepté
            assert await db.claim_gacha_roll(G, 1, 60) is not None  # tout de suite après : refusé
            assert await db.claim_gacha_roll(G, 2, 60) is None  # un autre membre n'est pas bloqué

            await db.release_gacha_roll(G, 1)  # AniList en panne : tirage rendu
            assert await db.claim_gacha_roll(G, 1, 60) is None

            card = {"id": 7, "name": "Gojo", "anime": "JJK", "image": None, "rarity": "mythic", "rank": 1}
            assert await db.add_gacha_card(G, 1, card) == 1
            assert await db.add_gacha_card(G, 1, card) == 2  # doublon
            await db.add_gacha_card(G, 1, {**card, "id": 8, "name": "Nobody", "rarity": "common", "rank": 4000})

            collection = await db.get_gacha_collection(G, 1)
            assert [(c["name"], c["copies"]) for c in collection] == [("Gojo", 2), ("Nobody", 1)]
            assert await db.get_gacha_collection(G, 2) == []
        finally:
            await db.disconnect()

    asyncio.run(scenario())
