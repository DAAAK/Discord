from database.connection import DatabaseConnection


class GifRepository(DatabaseConnection):

    async def add_gif(self, guild_id: int, name: str, url: str) -> bool:
        pool = self._get_pool()

        query = """
            INSERT INTO Gifs (GuildId, Name, Url)
            VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, url)

        return result != "INSERT 0 0"

    async def delete_gif(self, guild_id: int, name: str) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Gifs
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name)

        return result != "DELETE 0"

    async def get_gifs(self, guild_id: int) -> list[tuple[str, str]]:
        pool = self._get_pool()

        query = """
            SELECT Name, Url
            FROM Gifs
            WHERE GuildId = $1
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [(row["name"], row["url"]) for row in rows]

    async def update_gif(self, guild_id: int, name: str, new_url: str) -> bool:
        pool = self._get_pool()

        query = """
            UPDATE Gifs
            SET Url = $3
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, new_url)

        return result != "UPDATE 0"
