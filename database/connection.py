import asyncpg


class DatabaseConnection:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        if self.pool is not None:
            return

        self.pool = await asyncpg.create_pool(
            dsn=self.database_url, min_size=1, max_size=10, command_timeout=30
        )

        print("✅ Connexion PostgreSQL établie.")

    async def disconnect(self) -> None:
        if self.pool is None:
            return

        await self.pool.close()
        self.pool = None

        print("🔌 Connexion PostgreSQL fermée.")

    def _get_pool(self) -> asyncpg.Pool:
        if self.pool is None:
            raise RuntimeError("La connexion PostgreSQL n'est pas initialisée.")

        return self.pool

    async def test_connection(self) -> bool:
        pool = self._get_pool()

        async with pool.acquire() as connection:
            result = await connection.fetchval("SELECT 1;")

        return result == 1
