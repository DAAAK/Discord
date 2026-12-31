"""Fusion de 5 persos, statistiques d'activité, victoires au quiz (base PostgreSQL JETABLE)."""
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


def test_fusion_takes_five_different_cards_and_frees_them():
    async def scenario():
        db = await _fresh_database()
        try:
            for number in range(1, 7):  # 6 communs : les 5 moins populaires sont proposés
                await db.claim_gacha_card(G, 1, card(number, rank=3000 + number))
            await db.claim_gacha_card(G, 1, card(20, "rare", 2000))  # autre rareté : pas comptée

            offered = await db.gacha_fusion_cards(G, 1, "common", 5)
            assert [c["characterid"] for c in offered] == [6, 5, 4, 3, 2]
            assert await db.fuse_gacha_cards(G, 1, "common", [6, 5, 4, 3, 2], card(9, "rare", 1500))
            assert sorted(c["characterid"] for c in await db.get_gacha_collection(G, 1)) == [1, 9, 20]
            assert await db.gacha_owner(G, 6) is None  # redevenu libre
            assert await db.claim_gacha_card(G, 2, card(6))

            # Un perso échangé entre-temps, ou le nouveau déjà pris : rien ne bouge
            assert not await db.fuse_gacha_cards(G, 1, "common", [1, 6], card(10, "rare", 1400))
            await db.claim_gacha_card(G, 2, card(11, "rare", 1300))
            assert not await db.fuse_gacha_cards(G, 1, "rare", [9, 20], card(11, "rare", 1300))
            assert sorted(c["characterid"] for c in await db.get_gacha_collection(G, 1)) == [1, 9, 20]
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_locked_cards_are_not_offered_or_fused():
    async def scenario():
        db = await _fresh_database()
        try:
            for number in range(1, 7):
                await db.claim_gacha_card(G, 1, card(number, rank=3000 + number))
            await db.set_gacha_locks(G, 1, [5, 6, 1], [6, 5])  # 🔒 6 et 5 ; 1 reste libre
            assert [c["characterid"] for c in await db.gacha_fusion_cards(G, 1, "common", 5)] == [4, 3, 2, 1]
            assert await db.gacha_locked_count(G, 1, "common") == 2
            assert {c["characterid"]: c["locked"] for c in await db.get_gacha_collection(G, 1)}[6]
            # Verrouillé après l'ouverture de /fusion : la fusion est annulée
            assert not await db.fuse_gacha_cards(G, 1, "common", [6, 4, 3, 2, 1], card(9, "rare", 1500))
            await db.set_gacha_locks(G, 1, [5, 6], [6])  # déverrouille 5
            assert await db.gacha_locked_count(G, 1, "common") == 1
            await db.set_gacha_locks(G, 2, [6], [])  # pas son perso : rien ne change
            assert await db.gacha_locked_count(G, 1, "common") == 1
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
