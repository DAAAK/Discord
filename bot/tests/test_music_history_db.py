"""Historique musique en base (JETABLE) : du plus récent au plus ancien, 200 gardés par serveur."""
import asyncio
import os

import pytest

from database import Database
from database.repositories import music_history

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_history_keeps_the_latest_songs_of_each_server(monkeypatch):
    monkeypatch.setattr(music_history, "KEEP", 3)

    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)
            for number in range(5):
                await db.add_music_history(1, f"Son {number}", None, "Kaaris", 200, 42, number % 2 == 1)
            await db.add_music_history(2, "Autre serveur", "https://youtu.be/x", None, None, None, False)

            history = await db.get_music_history(1)
            assert [entry["title"] for entry in history] == ["Son 4", "Son 3", "Son 2"]  # 3 gardés
            assert history[1]["isdj"] and history[0]["requesterid"] == 42 and history[0]["playedat"]
            assert [entry["title"] for entry in await db.get_music_history(2)] == ["Autre serveur"]
        finally:
            await db.disconnect()
    asyncio.run(scenario())
