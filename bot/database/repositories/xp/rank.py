from database.connection import DatabaseConnection


class XPRankRepository(DatabaseConnection):

    @staticmethod
    def get_xp_stats(xp: int, level: int) -> tuple[int, int, int, int]:

        current_level_total_xp = level * level * 10
        next_level_total_xp = (level + 1) * (level + 1) * 10

        current_xp = max(0, xp - current_level_total_xp)

        next_level_xp = next_level_total_xp - current_level_total_xp

        xp_remaining = max(0, next_level_xp - current_xp)

        return (level, current_xp, next_level_xp, xp_remaining)

    async def get_user_rank(self, guild_id: int, user_id: int) -> int:
        pool = self._get_pool()

        query = """
            WITH me AS (
                SELECT Level, XP
                FROM UserXP
                WHERE GuildId = $1 AND UserId = $2
            )
            SELECT COUNT(*) + 1
            FROM UserXP u, me
            WHERE u.GuildId = $1
            AND (u.Level > me.Level OR (u.Level = me.Level AND u.XP > me.XP))
        """

        async with pool.acquire() as connection:
            result = await connection.fetchval(query, guild_id, user_id)

        return int(result or 1)
