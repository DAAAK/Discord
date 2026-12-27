"""/draft en base (JETABLE) : un serveur corrige, retire ou ajoute des persos, sans toucher aux autres serveurs."""
import asyncio
import os

import pytest

from cogs.games.draft.pool import draft_pool
from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_server_changes_are_saved_per_server():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM DraftCharacters")
            await db.save_draft_character(7, {"id": 127691, "name": "Gojo", "stats": {"strength": 3}, "rarity": "rare"})
            await db.save_draft_character(7, {"id": 40, "name": "Luffy"}, removed=True)
            bot = type("Bot", (), {"database": db})()
            mine = {f.id: f for f in await draft_pool(bot, 7)}
            other = {f.id: f for f in await draft_pool(bot, 8)}
            assert mine[127691].stat("strength") == 3 and mine[127691].rarity == "rare" and 40 not in mine
            assert other[127691].stat("strength") == 9 and other[127691].rarity == "mythic" and 40 in other
        finally:
            await db.disconnect()
    asyncio.run(scenario())
