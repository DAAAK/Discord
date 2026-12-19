import json

from database.connection import DatabaseConnection


class GuildOptionsRepository(DatabaseConnection):
    """Réglages des modules d'un serveur (colonne GuildSettings.Options), modifiés depuis le site."""

    async def get_guild_options(self, guild_id: int) -> dict:
        query = "SELECT Options FROM GuildSettings WHERE GuildId = $1"

        async with self._get_pool().acquire() as connection:
            value = await connection.fetchval(query, guild_id)

        return json.loads(value) if value else {}
