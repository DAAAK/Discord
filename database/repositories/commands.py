from database.connection import DatabaseConnection


class CommandRepository(DatabaseConnection):

    async def add_command(self, name: str, description: str) -> bool:

        pool = self._get_pool()

        query = """
            INSERT INTO Commands (
                Name,
                Description
            )
            VALUES ($1, $2)
            ON CONFLICT (Name) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, description)

        return result != "INSERT 0 0"

    async def update_command(self, name: str, description: str) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Commands
            SET Description = $2
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name, description)

        return result != "UPDATE 0"

    async def delete_command(self, name: str) -> bool:

        pool = self._get_pool()

        query = """
            DELETE FROM Commands
            WHERE Name = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, name)

        return result != "DELETE 0"

    async def get_all_commands(self) -> list[tuple[str, str]]:

        pool = self._get_pool()

        query = """
            SELECT Name, Description
            FROM Commands
            ORDER BY Name
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [(row["name"], row["description"]) for row in rows]
