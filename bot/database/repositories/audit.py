import json

from database.connection import DatabaseConnection


class AuditRepository(DatabaseConnection):
    """Historique des modifications de configuration (bot et site) + utilisation des commandes."""

    async def add_audit_entry(
        self, guild_id: int, actor_id: int | None, actor_name: str | None, action: str, details: dict
    ) -> None:
        query = """
            INSERT INTO AuditLog (GuildId, ActorId, ActorName, Source, Action, Details)
            VALUES ($1, $2, $3, 'bot', $4, $5::jsonb)
        """

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, actor_id, actor_name, action, json.dumps(details))

    async def count_command(self, guild_id: int, command: str) -> None:
        query = """
            INSERT INTO CommandStats (GuildId, Command, Uses, LastUsed) VALUES ($1, $2, 1, NOW())
            ON CONFLICT (GuildId, Command) DO UPDATE
            SET Uses = CommandStats.Uses + 1, LastUsed = NOW()
        """

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, command)
