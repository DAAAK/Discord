from database.connection import DatabaseConnection


class XPResetRepository(DatabaseConnection):
    """Remise à zéro de l'XP (/reset-xp) : un membre, ou tout le serveur."""

    async def reset_user_xp(self, guild_id: int, user_id: int) -> bool:
        """False si le membre n'avait pas d'XP (rien à remettre à zéro)."""
        query = "UPDATE UserXP SET XP = 0, Level = 0 WHERE GuildId = $1 AND UserId = $2 AND (XP > 0 OR Level > 0)"

        async with self._get_pool().acquire() as connection:
            result = await connection.execute(query, guild_id, user_id)

        return result.endswith(" 1")

    async def reset_guild_xp(self, guild_id: int) -> list[int]:
        """Remet tout le serveur à zéro ; retourne les membres qui avaient de l'XP (pour leurs rôles)."""
        query = """
            UPDATE UserXP SET XP = 0, Level = 0
            WHERE GuildId = $1 AND (XP > 0 OR Level > 0)
            RETURNING UserId
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [row["userid"] for row in rows]
