from database.connection import DatabaseConnection


class GifRepository(DatabaseConnection):

    async def add_gif(self, name: str, url: str) -> bool:

        pool = self._get_pool()

        query = """
            INSERT INTO Gifs (Name, Url)
            VALUES ($1, $2)
            ON CONFLICT (Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, url)

        return result != "INSERT 0 0"

    async def delete_gif(self, name: str) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Gifs
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name)

        return result != "DELETE 0"

    async def get_gifs(self) -> list[tuple[str, str]]:

        pool = self._get_pool()

        query = """
            SELECT Name, Url
            FROM Gifs
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [(row["name"], row["url"]) for row in rows]

    async def update_gif(self, name: str, new_url: str) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Gifs
            SET Url = $2
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, new_url)

        return result != "UPDATE 0"
