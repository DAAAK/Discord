"""Tests d'intégration PostgreSQL : lancés seulement si TEST_DATABASE_URL est défini.

⚠️ Base JETABLE uniquement (les tables sont créées et remplies) : jamais la base de production.
"""
import asyncio
import json
import os

import pytest

from database import Database
from services.commands_catalog import CommandInfo
from services.guild_settings import GuildSettingsService

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 555


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    await db.prepare_schema(None)  # idempotent
    return db


def test_repositories_on_fresh_database():
    async def scenario():
        db = await _fresh_database()
        try:
            await db.ensure_members(G, [(1, "a"), (2, "b")])
            await db.ensure_members(G, [(1, "a2")])
            assert sorted(await db.get_leaderboard(G)) == [(1, "a2", 0, 0), (2, "b", 0, 0)]

            await db.set_level_role(G, 5, 900)
            await db.set_level_role(G, 1, 800)
            await db.set_level_role(G, 5, 901)
            assert await db.get_level_roles(G) == [(1, 800), (5, 901)]

            assert await db.add_warning(G, 7, 1, "spam") == 1
            assert await db.add_warning(G, 7, 1, "flood") == 2
            assert await db.clear_warnings(G, 7) == 2

            await db.count_command(G, "rank")
            await db.count_command(G, "rank")
            async with db.pool.acquire() as connection:
                uses = await connection.fetchval("SELECT Uses FROM CommandStats WHERE GuildId=$1", G)
                await connection.execute(
                    "INSERT INTO GuildSettings (GuildId, Options) VALUES ($1, $2::jsonb)",
                    G, json.dumps({"xp": {"xpPerMessage": 20}}),
                )
            assert uses == 2

            xp = await GuildSettingsService(db).options(G, "xp")
            assert xp["xpPerMessage"] == 20 and xp["cooldownSeconds"] == 120

            catalog = [CommandInfo("rank", "Ton rang", "xp", False), CommandInfo("setup", "Config", None, True)]
            assert await db.replace_bot_commands(catalog)
            assert not await db.replace_bot_commands(list(reversed(catalog)))  # rien n'a changé
            assert await db.replace_bot_commands(catalog[:1])

            assert await db.create_playlist(G, 1, "Chill")
            assert not await db.create_playlist(G, 1, "chill")  # insensible à la casse
        finally:
            await db.disconnect()

    asyncio.run(scenario())
