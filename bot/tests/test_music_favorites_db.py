"""Favoris du serveur en base (JETABLE) : ❤️ ajoute, re-❤️ enlève, une playlist par serveur."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_heart_adds_then_removes_and_keeps_positions(monkeypatch):
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)
            assert await db.get_favorites(1) == []

            for name in ("A", "B", "C"):
                assert await db.toggle_favorite(1, 999, name, f"https://youtu.be/{name}", "Kaaris", 200, None)
            assert await db.toggle_favorite(1, 999, "B", "https://youtu.be/B", "Kaaris", 200, None) is False

            assert [row["title"] for row in await db.get_favorites(1)] == ["A", "C"]
            playlist = await db.get_guild_playlist(1, "favoris du serveur")  # une vraie playlist du serveur
            assert [row["position"] for row in await db.get_playlist_tracks(playlist["id"])] == [1, 2]
            assert await db.get_favorites(2) == []  # chaque serveur a les siens
        finally:
            await db.disconnect()
    asyncio.run(scenario())
