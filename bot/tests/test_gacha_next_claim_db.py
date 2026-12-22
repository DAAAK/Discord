"""Gacha (base PostgreSQL JETABLE) : quand un membre pourra claim de nouveau, sans rien réserver."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_next_claim_is_read_without_taking_it():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM GachaClaims WHERE GuildId = 881")
            assert await db.next_gacha_claim(881, 1, 60) is None  # jamais claim
            assert await db.take_gacha_claim(881, 1, 60) is None
            first = await db.next_gacha_claim(881, 1, 60)
            assert first is not None and await db.next_gacha_claim(881, 1, 60) == first  # lire ne change rien
            assert await db.next_gacha_claim(881, 1, 0) is None  # pas de délai
            async with db.pool.acquire() as connection:
                await connection.execute("UPDATE GachaClaims SET LastClaimAt = NOW() - INTERVAL '2 hours' WHERE GuildId = 881")
            assert await db.next_gacha_claim(881, 1, 60) is None
        finally:
            await db.disconnect()
    asyncio.run(scenario())
