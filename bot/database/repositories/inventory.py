from database.connection import DatabaseConnection

KEEP = 30  # entrées d'historique gardées par membre


class InventoryRepository(DatabaseConnection):
    """/inventory : historique de ce que le membre a reçu, et ses boosts en cours. /reset-economy."""

    async def log_reward(self, guild_id: int, user_id: int, source: str, text: str) -> None:
        """`source` : shop, gift, wheel ou chest. Les plus anciennes entrées au-delà de 30 sont effacées."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(
                    "INSERT INTO RewardLog (GuildId, UserId, Source, Text) VALUES ($1, $2, $3, $4)",
                    guild_id, user_id, source, text[:500],
                )
                await connection.execute(
                    """DELETE FROM RewardLog WHERE GuildId = $1 AND UserId = $2 AND Id NOT IN (
                           SELECT Id FROM RewardLog WHERE GuildId = $1 AND UserId = $2
                           ORDER BY CreatedAt DESC, Id DESC LIMIT $3)""", guild_id, user_id, KEEP,
                )

    async def get_rewards(self, guild_id: int, user_id: int, limit: int = 10) -> list[dict]:
        """Dernières entrées, de la plus récente à la plus ancienne : [{"source", "text", "createdat"}]."""
        query = """
            SELECT Source, Text, CreatedAt FROM RewardLog WHERE GuildId = $1 AND UserId = $2
            ORDER BY CreatedAt DESC, Id DESC LIMIT $3
        """
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, user_id, limit)]

    async def get_boosts(self, guild_id: int, user_id: int) -> dict:
        """Boosts en cours : {"xp": (multiplicateur %, fin) ou None, "coins": idem}."""
        query = """
            SELECT 'xp' AS kind, Multiplier, ExpiresAt FROM XPBoosts
            WHERE GuildId = $1 AND UserId = $2 AND ExpiresAt > NOW()
            UNION ALL
            SELECT 'coins', Multiplier, ExpiresAt FROM CoinBoosts
            WHERE GuildId = $1 AND UserId = $2 AND ExpiresAt > NOW()
        """
        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id)
        boosts = {"xp": None, "coins": None}
        boosts.update({row["kind"]: (row["multiplier"], row["expiresat"]) for row in rows})
        return boosts

    async def reset_economy(self, guild_id: int, user_id: int | None = None) -> int:
        """Remet l'économie à zéro pour un membre (ou tout le serveur si user_id est None) : pièces, série /daily,
        objets en réserve (portefeuille effacé), boosts et historique. La personnalisation achetée reste.
        Retourne le nombre de membres qui avaient quelque chose."""
        where, values = ("GuildId = $1 AND UserId = $2", (guild_id, user_id)) if user_id else ("GuildId = $1", (guild_id,))
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                users = set()
                for table in ("Wallets", "XPBoosts", "CoinBoosts", "RewardLog"):
                    rows = await connection.fetch(f"DELETE FROM {table} WHERE {where} RETURNING UserId", *values)
                    users.update(row["userid"] for row in rows)
                return len(users)
