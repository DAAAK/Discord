from database.connection import DatabaseConnection

ITEM_COLUMNS = "Id, Kind, Name, Description, Price, RoleId, DurationHours, Amount, Rarity, Emoji, Stock, Enabled"


class ShopError(Exception):
    """Achat impossible : `reason` vaut "missing" (article retiré), "stock" (épuisé) ou "funds" (pas assez)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class ShopRepository(DatabaseConnection):
    """Boutique du serveur : articles (créés sur le site) et achats, dont les rôles temporaires."""

    async def get_shop_items(self, guild_id: int) -> list[dict]:
        """Articles en vente, du moins cher au plus cher."""
        query = f"SELECT {ITEM_COLUMNS} FROM ShopItems WHERE GuildId = $1 AND Enabled ORDER BY Price, Id"
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id)]

    async def buy_shop_item(self, guild_id: int, user_id: int, item_id: int) -> tuple[dict, int, int]:
        """Achat tout ou rien : (article, nouveau solde, n° de l'achat). Lève ShopError sinon."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                item = await connection.fetchrow(
                    f"SELECT {ITEM_COLUMNS} FROM ShopItems WHERE GuildId = $1 AND Id = $2 AND Enabled FOR UPDATE",
                    guild_id, item_id,
                )
                if item is None:
                    raise ShopError("missing")
                if item["stock"] is not None and item["stock"] <= 0:
                    raise ShopError("stock")

                balance = await connection.fetchval(
                    "UPDATE Wallets SET Balance = Balance - $3 WHERE GuildId = $1 AND UserId = $2 AND Balance >= $3 "
                    "RETURNING Balance", guild_id, user_id, item["price"],
                )
                if balance is None:
                    raise ShopError("funds")

                if item["stock"] is not None:
                    await connection.execute("UPDATE ShopItems SET Stock = Stock - 1 WHERE Id = $1", item_id)
                purchase = await connection.fetchval(
                    """INSERT INTO ShopPurchases (GuildId, UserId, ItemId, ItemName, Price, RoleId, ExpiresAt)
                       VALUES ($1, $2, $3, $4, $5, $6, NOW() + make_interval(hours => $7)) RETURNING Id""",
                    guild_id, user_id, item_id, item["name"], item["price"], item["roleid"],
                    item["durationhours"] if item["kind"] == "role" else None,
                )
                return dict(item), balance, purchase

    async def refund_shop_purchase(self, purchase_id: int) -> None:
        """Rôle impossible à donner : pièces rendues, article remis en stock, achat annulé."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                row = await connection.fetchrow(
                    "UPDATE ShopPurchases SET Ended = TRUE WHERE Id = $1 AND NOT Ended "
                    "RETURNING GuildId, UserId, ItemId, Price", purchase_id,
                )
                if row is None:
                    return
                await connection.execute(
                    "UPDATE Wallets SET Balance = Balance + $3 WHERE GuildId = $1 AND UserId = $2",
                    row["guildid"], row["userid"], row["price"],
                )
                await connection.execute(
                    "UPDATE ShopItems SET Stock = Stock + 1 WHERE Id = $1 AND Stock IS NOT NULL", row["itemid"]
                )

    async def expired_shop_roles(self) -> list[dict]:
        """Rôles temporaires arrivés à échéance (tous serveurs), à retirer."""
        query = """
            SELECT Id, GuildId, UserId, RoleId FROM ShopPurchases
            WHERE NOT Ended AND ExpiresAt IS NOT NULL AND ExpiresAt <= NOW() AND RoleId IS NOT NULL LIMIT 200
        """
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query)]

    async def end_shop_purchase(self, purchase_id: int) -> None:
        async with self._get_pool().acquire() as connection:
            await connection.execute("UPDATE ShopPurchases SET Ended = TRUE WHERE Id = $1", purchase_id)
