from database.connection import DatabaseConnection


class LevelRolesRepository(DatabaseConnection):
    """Récompenses de niveau : un rôle donné quand un membre atteint un niveau."""

    async def get_level_roles(self, guild_id: int) -> list[tuple[int, int]]:
        """[(niveau, rôle)] triés par niveau."""
        query = "SELECT Level, RoleId FROM LevelRoles WHERE GuildId = $1 ORDER BY Level"

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [(row["level"], row["roleid"]) for row in rows]

    async def set_level_role(self, guild_id: int, level: int, role_id: int) -> None:
        query = """
            INSERT INTO LevelRoles (GuildId, Level, RoleId) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, Level) DO UPDATE SET RoleId = EXCLUDED.RoleId
        """

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, level, role_id)

    async def delete_level_role(self, guild_id: int, level: int) -> bool:
        query = "DELETE FROM LevelRoles WHERE GuildId = $1 AND Level = $2"

        async with self._get_pool().acquire() as connection:
            result = await connection.execute(query, guild_id, level)

        return result != "DELETE 0"
