import io
import zipfile

from database.connection import DatabaseConnection

# Sessions du site : inutiles à sauvegarder (les membres se reconnectent).
SKIPPED_TABLES = {"session"}


class BackupRepository(DatabaseConnection):
    """Copie de toutes les tables en CSV, dans une archive zip (voir tools/restore_backup.py)."""

    async def dump_tables(self) -> bytes:
        archive = io.BytesIO()

        async with self._get_pool().acquire() as connection:
            tables = await connection.fetch(
                """SELECT table_name FROM information_schema.tables
                   WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY table_name"""
            )

            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as files:
                for row in tables:
                    name = row["table_name"]

                    if name in SKIPPED_TABLES:
                        continue

                    data = io.BytesIO()
                    await connection.copy_from_table(name, output=data, format="csv", header=True)
                    files.writestr(f"{name}.csv", data.getvalue())

        return archive.getvalue()
