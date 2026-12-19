from database.connection import DatabaseConnection


class WarningsRepository(DatabaseConnection):
    """Avertissements (/warn) par membre et par serveur."""

    async def add_warning(self, guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
        """Ajoute un avertissement et retourne le total du membre."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "INSERT INTO Warnings (GuildId, UserId, ModeratorId, Reason) VALUES ($1, $2, $3, $4)",
                guild_id, user_id, moderator_id, reason,
            )
            return await connection.fetchval(
                "SELECT COUNT(*) FROM Warnings WHERE GuildId = $1 AND UserId = $2", guild_id, user_id
            )

    async def get_warnings(self, guild_id: int, user_id: int) -> list[dict]:
        query = """
            SELECT Id, ModeratorId, Reason, CreatedAt FROM Warnings
            WHERE GuildId = $1 AND UserId = $2 ORDER BY CreatedAt DESC
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id)

        return [dict(row) for row in rows]

    async def clear_warnings(self, guild_id: int, user_id: int) -> int:
        query = "DELETE FROM Warnings WHERE GuildId = $1 AND UserId = $2"

        async with self._get_pool().acquire() as connection:
            result = await connection.execute(query, guild_id, user_id)

        return int(result.split()[-1])
