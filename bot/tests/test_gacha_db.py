"""Gacha (base PostgreSQL JETABLE) : délai entre tirages, collection, échanges."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 778


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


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


def test_gacha_trades_are_all_or_nothing():
    async def scenario():
        db = await _fresh_database()
        try:
            def card(id_, name, rarity="common", rank=4000):
                return {"id": id_, "name": name, "anime": "A", "image": None, "rarity": rarity, "rank": rank}

            await db.add_gacha_card(G, 1, card(7, "Gojo", "mythic", 1))
            await db.add_gacha_card(G, 1, card(7, "Gojo", "mythic", 1))  # 2 exemplaires
            await db.add_gacha_card(G, 2, card(9, "Miku", "legendary", 90))

            assert (await db.search_gacha_cards(G, 1, "goj"))[0]["name"] == "Gojo"
            assert await db.trade_gacha_cards(G, 1, 7, 2, 9)  # Gojo contre Miku
            assert [(c["name"], c["copies"]) for c in await db.get_gacha_collection(G, 1)] == [("Gojo", 1), ("Miku", 1)]
            assert [(c["name"], c["copies"]) for c in await db.get_gacha_collection(G, 2)] == [("Gojo", 1)]

            # Miku n'est plus chez 2 : rien ne bouge (Gojo reste chez 1)
            assert not await db.trade_gacha_cards(G, 1, 7, 2, 9)
            assert [c["name"] for c in await db.get_gacha_collection(G, 1)] == ["Gojo", "Miku"]

            assert await db.trade_gacha_cards(G, 1, 9, 2, None)  # cadeau
            assert [c["name"] for c in await db.get_gacha_collection(G, 2)] == ["Gojo", "Miku"]
            assert await db.get_gacha_card(G, 1, 9) is None
        finally:
            await db.disconnect()

    asyncio.run(scenario())
