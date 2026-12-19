import re

import asyncpg

# Tables qui existaient avant le multi-serveur.
LEGACY_TABLES = ["userxp", "gifs", "webtoons", "streamers", "commands"]

UNIQUE_CONSTRAINTS = """
    SELECT c.conname, c.contype, array_agg(a.attname::text ORDER BY a.attnum) AS cols
    FROM pg_constraint c
    JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY(c.conkey)
    WHERE c.conrelid = $1::regclass AND c.contype IN ('p', 'u')
    GROUP BY c.conname, c.contype
"""

UNIQUE_INDEXES = """
    SELECT i.relname, pg_get_indexdef(i.oid) AS definition
    FROM pg_index x
    JOIN pg_class i ON i.oid = x.indexrelid
    WHERE x.indrelid = $1::regclass AND x.indisunique
    AND NOT EXISTS (SELECT 1 FROM pg_constraint c WHERE c.conindid = x.indexrelid)
"""


async def _has_guild_column(connection: asyncpg.Connection, table: str) -> bool:
    return bool(await connection.fetchval(
        "SELECT 1 FROM information_schema.columns WHERE table_name = $1 AND column_name = 'guildid'",
        table,
    ))


async def _scope_uniques_by_guild(connection: asyncpg.Connection, table: str) -> None:
    """Chaque contrainte d'unicité (ex. UNIQUE(Name)) devient UNIQUE(GuildId, Name)."""
    for row in await connection.fetch(UNIQUE_CONSTRAINTS, table):
        kind = "PRIMARY KEY" if row["contype"] == "p" else "UNIQUE"
        columns = ", ".join(["guildid", *row["cols"]])

        await connection.execute(f'ALTER TABLE {table} DROP CONSTRAINT "{row["conname"]}"')
        await connection.execute(f"ALTER TABLE {table} ADD {kind} ({columns})")

    for row in await connection.fetch(UNIQUE_INDEXES, table):
        definition = re.sub(r"(USING \w+ \()", r"\1guildid, ", row["definition"], count=1)

        await connection.execute(f'DROP INDEX "{row["relname"]}"')
        await connection.execute(definition)


async def migrate_to_multi_guild(pool: asyncpg.Pool, legacy_guild_id: int | None) -> None:
    async with pool.acquire() as connection:
        for table in LEGACY_TABLES:
            if await connection.fetchval("SELECT to_regclass($1)", table) is None:
                continue

            if await _has_guild_column(connection, table):
                continue

            async with connection.transaction():
                count = await connection.fetchval(f"SELECT COUNT(*) FROM {table}")

                if count and legacy_guild_id is None:
                    raise RuntimeError(
                        f"La table {table} contient des données sans serveur : "
                        "renseigne GUILD_ID dans .env pour les rattacher à ton serveur."
                    )

                await connection.execute(f"ALTER TABLE {table} ADD COLUMN GuildId BIGINT")
                await connection.execute(f"UPDATE {table} SET GuildId = $1", legacy_guild_id)
                await connection.execute(f"ALTER TABLE {table} ALTER COLUMN GuildId SET NOT NULL")
                await _scope_uniques_by_guild(connection, table)

            print(f"🔁 Table {table} migrée en multi-serveur ({count} ligne(s)).")
