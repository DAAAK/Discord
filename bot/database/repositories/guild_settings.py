import json

from database.connection import DatabaseConnection
from database.migrations import migrate_to_multi_guild
from database.schema import create_schema


def _parse(row) -> dict:
    return {
        "modules": list(row["modules"]),
        "channels": {key: int(value) for key, value in json.loads(row["channels"]).items()},
    }


class GuildSettingsRepository(DatabaseConnection):
    """Configuration de chaque serveur : modules, salons et messages permanents."""

    async def prepare_schema(self, legacy_guild_id: int | None) -> None:
        pool = self._get_pool()

        # Anciennes tables sans GuildId d'abord, puis création de tout ce qui manque.
        await migrate_to_multi_guild(pool, legacy_guild_id)

        async with pool.acquire() as connection:
            await create_schema(connection)

    async def get_guild_settings(self, guild_id: int) -> dict | None:
        """None si le serveur n'a jamais été configuré avec /setup."""
        query = "SELECT Modules, Channels FROM GuildSettings WHERE GuildId = $1 AND ConfiguredAt IS NOT NULL"

        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id)

        return _parse(row) if row else None

    async def save_guild_settings(self, guild_id: int, modules: list[str], channels: dict[str, int]) -> None:
        query = """
            INSERT INTO GuildSettings (GuildId, Modules, Channels, ConfiguredAt)
            VALUES ($1, $2, $3::jsonb, NOW())
            ON CONFLICT (GuildId) DO UPDATE
            SET Modules = $2, Channels = $3::jsonb, ConfiguredAt = NOW()
        """

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, modules, json.dumps(channels))

    async def get_guild_message(self, guild_id: int, key: str) -> tuple[int, int] | None:
        """(salon, message) d'un message permanent du bot (menu help, liste webtoons...)."""
        query = "SELECT Messages -> $2 FROM GuildSettings WHERE GuildId = $1"

        async with self._get_pool().acquire() as connection:
            value = await connection.fetchval(query, guild_id, key)

        return tuple(json.loads(value)) if value else None

    async def set_guild_message(self, guild_id: int, key: str, channel_id: int, message_id: int) -> None:
        query = """
            INSERT INTO GuildSettings (GuildId, Messages)
            VALUES ($1, jsonb_build_object($2::text, jsonb_build_array($3::bigint, $4::bigint)))
            ON CONFLICT (GuildId) DO UPDATE
            SET Messages = GuildSettings.Messages || EXCLUDED.Messages
        """

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, key, channel_id, message_id)

    async def get_all_guild_messages(self, key: str) -> list[tuple[int, int, int]]:
        """[(serveur, salon, message)] pour un type de message, tous serveurs confondus."""
        query = "SELECT GuildId, Messages -> $1 AS value FROM GuildSettings WHERE Messages ? $1"

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, key)

        return [(row["guildid"], *json.loads(row["value"])) for row in rows]
