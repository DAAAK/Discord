from database.connection import DatabaseConnection


class WebtoonRepository(DatabaseConnection):

    async def get_all_webtoons(self) -> list[tuple[str, int, str]]:

        pool = self._get_pool()

        query = """
            SELECT Name, Chapter, Status
            FROM Webtoons
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [(row["name"], row["chapter"], row["status"]) for row in rows]

    async def add_webtoon(self, name: str, chapter: int, status: str) -> bool:

        pool = self._get_pool()

        query = """
            INSERT INTO Webtoons (Name, Chapter, Status)
            VALUES ($1, $2, $3)
            ON CONFLICT (Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, chapter, status)

        return result != "INSERT 0 0"

    async def delete_webtoon(self, name: str) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Webtoons
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name)

        return result != "DELETE 0"

    async def update_webtoon(self, name: str, chapter: int, status: str) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Webtoons
            SET Chapter = $2,
                Status = $3
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, chapter, status)

        return result != "UPDATE 0"
