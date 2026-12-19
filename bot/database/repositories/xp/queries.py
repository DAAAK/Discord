from database.connection import DatabaseConnection


class XPQueryRepository(DatabaseConnection):

    async def get_user_xp(self, guild_id: int, user_id: int) -> int:
        pool = self._get_pool()

        query = """
            SELECT XP
            FROM UserXP
            WHERE GuildId = $1 AND UserId = $2
        """

        async with pool.acquire() as connection:
            result = await connection.fetchval(query, guild_id, user_id)

        return int(result) if result is not None else 0

    async def get_user_level(self, guild_id: int, user_id: int) -> int:
        pool = self._get_pool()

        query = """
            SELECT Level
            FROM UserXP
            WHERE GuildId = $1 AND UserId = $2
        """

        async with pool.acquire() as connection:
            result = await connection.fetchval(query, guild_id, user_id)

        return int(result) if result is not None else 0

    async def get_leaderboard(self, guild_id: int) -> list[tuple[int, str, int, int]]:
        pool = self._get_pool()

        query = """
            SELECT UserId, UserName, Level, XP
            FROM UserXP
            WHERE GuildId = $1
            ORDER BY Level DESC, XP DESC, UserId
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [
            (row["userid"], row["username"], row["level"], row["xp"]) for row in rows
        ]
