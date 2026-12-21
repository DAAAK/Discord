"""Clips Medal (base PostgreSQL JETABLE) : compte des clips postés aujourd'hui (limite par jour)."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 779


def test_clips_posted_today_are_counted_per_member():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)

            assert await db.clips_today(G, 1) == 0
            await db.record_clip(G, 1, "https://medal.tv/a", 10)
            await db.record_clip(G, 1, "https://medal.tv/b", 11)
            await db.record_clip(G, 2, "https://medal.tv/c", 12)
            assert await db.clips_today(G, 1) == 2 and await db.clips_today(G, 2) == 1

            async with db.pool.acquire() as connection:  # un clip d'hier ne compte plus
                await connection.execute("UPDATE ClipPosts SET PostedAt = NOW() - INTERVAL '1 day' WHERE MessageId = 10")
            assert await db.clips_today(G, 1) == 1
        finally:
            await db.disconnect()

    asyncio.run(scenario())
