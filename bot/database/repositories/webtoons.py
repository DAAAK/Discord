from database.connection import DatabaseConnection


class WebtoonRepository(DatabaseConnection):

    async def get_all_webtoons(self, guild_id: int) -> list[tuple[str, int, str]]:
        pool = self._get_pool()

        query = """
            SELECT Name, Chapter, Status
            FROM Webtoons
            WHERE GuildId = $1
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [(row["name"], row["chapter"], row["status"]) for row in rows]

    async def add_webtoon(self, guild_id: int, name: str, chapter: int, status: str) -> bool:
        pool = self._get_pool()

        query = """
            INSERT INTO Webtoons (GuildId, Name, Chapter, Status)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (GuildId, Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, chapter, status)

        return result != "INSERT 0 0"

    async def delete_webtoon(self, guild_id: int, name: str) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Webtoons
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name)

        return result != "DELETE 0"

    async def update_webtoon(self, guild_id: int, name: str, chapter: int, status: str) -> bool:
        pool = self._get_pool()

        query = """
            UPDATE Webtoons
            SET Chapter = $3,
                Status = $4
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, chapter, status)

        return result != "UPDATE 0"
