from database.connection import DatabaseConnection


class CommandRepository(DatabaseConnection):
    """Entrées personnalisées du menu /help, par serveur."""

    async def add_command(self, guild_id: int, name: str, description: str) -> bool:
        pool = self._get_pool()

        query = """
            INSERT INTO Commands (GuildId, Name, Description)
            VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, description)

        return result != "INSERT 0 0"

    async def update_command(self, guild_id: int, name: str, description: str) -> bool:
        pool = self._get_pool()

        query = """
            UPDATE Commands
            SET Description = $3
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name, description)

        return result != "UPDATE 0"

    async def delete_command(self, guild_id: int, name: str) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Commands
            WHERE GuildId = $1 AND Name = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, name)

        return result != "DELETE 0"

    async def get_all_commands(self, guild_id: int) -> list[tuple[str, str]]:
        pool = self._get_pool()

        query = """
            SELECT Name, Description
            FROM Commands
            WHERE GuildId = $1
            ORDER BY Name
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [(row["name"], row["description"]) for row in rows]
