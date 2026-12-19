"""Restaure une sauvegarde nocturne (zip de CSV) dans une base PostgreSQL.

    python bot/tools/restore_backup.py sauvegarde-2026-12-19.zip "postgresql://..." --yes

⚠️ Les tables présentes dans le zip sont VIDÉES puis remplies avec la sauvegarde.
Le schéma doit déjà exister : démarre le bot une fois sur la base (il crée les tables).
"""
import argparse
import asyncio
import csv
import io
import zipfile

import asyncpg


async def _restore_table(connection: asyncpg.Connection, table: str, data: bytes) -> int:
    columns = next(csv.reader(io.StringIO(data.decode("utf-8").split("\n", 1)[0])))
    await connection.copy_to_table(table, source=io.BytesIO(data), columns=columns, format="csv", header=True)

    return await connection.fetchval(f'SELECT COUNT(*) FROM "{table}"')


async def _reset_sequences(connection: asyncpg.Connection) -> None:
    """Les identifiants auto (BIGSERIAL, IDENTITY) repartent après le plus grand restauré."""
    rows = await connection.fetch(
        """SELECT table_name, column_name FROM information_schema.columns
           WHERE table_schema = 'public' AND (column_default LIKE 'nextval%' OR is_identity = 'YES')"""
    )

    for row in rows:
        table, column = row["table_name"], row["column_name"]
        await connection.execute(
            f"""SELECT setval(pg_get_serial_sequence('"{table}"', '{column}'),
                       COALESCE((SELECT MAX("{column}") FROM "{table}"), 0) + 1, false)"""
        )


async def restore(archive_path: str, database_url: str) -> None:
    with zipfile.ZipFile(archive_path) as archive:
        files = {name.removesuffix(".csv"): archive.read(name) for name in archive.namelist() if name.endswith(".csv")}

    connection = await asyncpg.connect(database_url)

    try:
        async with connection.transaction():
            names = ", ".join(f'"{table}"' for table in files)
            await connection.execute(f"TRUNCATE {names} CASCADE")

            # Les tables liées (PlaylistTracks -> Playlists) passent après leur table parente.
            pending = dict(files)

            while pending:
                restored = False

                for table, data in list(pending.items()):
                    try:
                        async with connection.transaction():
                            count = await _restore_table(connection, table, data)
                    except asyncpg.ForeignKeyViolationError:
                        continue  # réessayée au tour suivant, après sa table parente

                    print(f"✅ {table} : {count} ligne(s)")
                    del pending[table]
                    restored = True

                if not restored:
                    raise RuntimeError(f"Tables impossibles à restaurer : {', '.join(pending)}")

            await _reset_sequences(connection)
    finally:
        await connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("archive", help="Fichier .zip de la sauvegarde")
    parser.add_argument("database_url", help="URL PostgreSQL de la base à restaurer")
    parser.add_argument("--yes", action="store_true", help="Confirme l'écrasement des tables")
    args = parser.parse_args()

    if not args.yes:
        parser.error("ajoute --yes pour confirmer : les tables de la sauvegarde seront écrasées.")

    asyncio.run(restore(args.archive, args.database_url))
    print("🗄️ Restauration terminée.")


if __name__ == "__main__":
    main()
