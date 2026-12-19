"""Sauvegarde / restauration et suivi des démarrages, sur une base JETABLE (TEST_DATABASE_URL)."""
import asyncio
import io
import os
import sys
import zipfile
from pathlib import Path

import pytest

from database import Database

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from restore_backup import restore  # noqa: E402

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


async def _fresh() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


def test_crash_and_restart_loop_detection():
    async def scenario():
        db = await _fresh()
        try:
            first = await db.start_run()
            assert first.crashed_at is None and first.recent_starts == 1

            second = await db.start_run()  # le premier ne s'est pas arrêté proprement
            assert second.crashed_at is not None and second.recent_starts == 2

            await db.record_run_error(second.run_id, "Traceback: boom")
            third = await db.start_run()
            assert third.last_error == "Traceback: boom" and third.recent_starts == 3

            await db.stop_run(third.run_id)
            assert (await db.start_run()).crashed_at is None
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_backup_then_restore(tmp_path):
    async def scenario():
        db = await _fresh()
        try:
            await db.ensure_members(1, [(10, "Daphné, \"la\" cowgirl")])
            assert await db.create_playlist(1, 10, "Saloon")
            async with db.pool.acquire() as connection:
                playlist_id = await connection.fetchval("SELECT Id FROM Playlists")
            await db.add_playlist_tracks(playlist_id, [
                {"title": "Titre, avec virgule", "url": "https://x/1"},
                {"title": "Deux", "url": "https://x/2"},
            ])

            data = await db.dump_tables()
            names = zipfile.ZipFile(io.BytesIO(data)).namelist()
            assert "userxp.csv" in names and "playlisttracks.csv" in names

            archive = tmp_path / "sauvegarde.zip"
            archive.write_bytes(data)

            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM Playlists; DELETE FROM UserXP;")

            await restore(str(archive), URL)

            async with db.pool.acquire() as connection:
                assert await connection.fetchval("SELECT UserName FROM UserXP") == "Daphné, \"la\" cowgirl"
                assert await connection.fetchval("SELECT COUNT(*) FROM PlaylistTracks") == 2
                # Les identifiants repartent après les valeurs restaurées
                new_id = await connection.fetchval(
                    "INSERT INTO Playlists (GuildId, UserId, Name) VALUES (1, 10, 'Autre') RETURNING Id"
                )
                assert new_id > await connection.fetchval("SELECT MIN(Id) FROM Playlists")
        finally:
            await db.disconnect()

    asyncio.run(scenario())
