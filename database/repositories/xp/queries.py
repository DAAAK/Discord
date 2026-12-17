from database.connection import DatabaseConnection


class XPQueryRepository(DatabaseConnection):

    async def get_user_xp(self, user_id: int) -> int:

        pool = self._get_pool()

        query = """
            SELECT XP
            FROM UserXP
            WHERE UserId = $1
        """

        async with pool.acquire() as connection:
            result = await connection.fetchval(query, user_id)

        return int(result) if result is not None else 0

    async def get_user_level(self, user_id: int) -> int:

        pool = self._get_pool()

        query = """
            SELECT Level
            FROM UserXP
            WHERE UserId = $1
        """

        async with pool.acquire() as connection:
            result = await connection.fetchval(query, user_id)

        return int(result) if result is not None else 0

    async def get_leaderboard(self) -> list[tuple[int, str, int, int]]:

        pool = self._get_pool()

        query = """
            SELECT
                UserId,
                UserName,
                Level,
                XP
            FROM UserXP
            ORDER BY Level DESC, XP DESC
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [
            (row["userid"], row["username"], row["level"], row["xp"]) for row in rows
        ]
