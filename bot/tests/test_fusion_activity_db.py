"""Fusion des doublons, statistiques d'activité, victoires au quiz (base PostgreSQL JETABLE)."""
import asyncio
import os
from datetime import datetime, timezone

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 779


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


def card(id_, rarity="common", rank=4000):
    return {"id": id_, "name": f"Perso {id_}", "anime": "A", "image": None, "rarity": rarity, "rank": rank}


def test_fusion_takes_duplicates_and_keeps_one_of_each():
    async def scenario():
        db = await _fresh_database()
        try:
            for _ in range(4):  # perso 1 : 4 exemplaires (3 doublons)
                await db.add_gacha_card(G, 1, card(1))
            for _ in range(3):  # perso 2 : 3 exemplaires (2 doublons)
                await db.add_gacha_card(G, 1, card(2))
            await db.add_gacha_card(G, 1, card(3, "rare", 2000))  # autre rareté : pas compté

            assert await db.count_gacha_duplicates(G, 1, "common") == 5
            copies = await db.fuse_gacha_duplicates(G, 1, "common", 5, card(9, "rare", 1500))
            assert copies == 1

            collection = {c["characterid"]: c["copies"] for c in await db.get_gacha_collection(G, 1)}
            assert collection == {1: 1, 2: 1, 3: 1, 9: 1}  # chaque perso garde un exemplaire
            assert await db.count_gacha_duplicates(G, 1, "common") == 0
            # Plus assez de doublons : rien ne change
            assert await db.fuse_gacha_duplicates(G, 1, "common", 5, card(10, "rare", 1400)) is None
            assert 10 not in {c["characterid"] for c in await db.get_gacha_collection(G, 1)}
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_activity_counters_add_up_and_quiz_wins():
    async def scenario():
        db = await _fresh_database()
        try:
            hour = datetime(2026, 12, 1, 20, tzinfo=timezone.utc)
            await db.add_activity([(G, hour, 3, 10, 1, 0)])
            await db.add_activity([(G, hour, 2, 5, 0, 1)])
            async with db.pool.acquire() as connection:
                row = await connection.fetchrow("SELECT * FROM ServerActivity WHERE GuildId = $1", G)
            assert (row["messages"], row["voiceminutes"], row["joins"], row["leaves"]) == (5, 15, 1, 1)

            await db.prune_activity()  # plus de 400 jours ? non : gardé
            assert await db.add_quiz_win(G, 1) == 1
            assert await db.add_quiz_win(G, 1) == 2
        finally:
            await db.disconnect()

    asyncio.run(scenario())
