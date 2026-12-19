from database.connection import DatabaseConnection


class BotCommandsRepository(DatabaseConnection):
    """Liste des commandes du bot (table BotCommands), lue par le site d'administration."""

    async def replace_bot_commands(self, commands) -> bool:
        """Remplace la liste par celle du code. Retourne True si elle a changé."""
        rows = sorted((c.name, c.description, c.module, c.staff) for c in commands)
        pool = self._get_pool()

        async with pool.acquire() as connection, connection.transaction():
            current = await connection.fetch(
                "SELECT Name, Description, Module, StaffOnly FROM BotCommands ORDER BY Name"
            )

            if [tuple(row) for row in current] == rows:
                return False

            await connection.execute("DELETE FROM BotCommands")
            await connection.executemany(
                "INSERT INTO BotCommands (Name, Description, Module, StaffOnly) VALUES ($1, $2, $3, $4)",
                rows,
            )

        return True
