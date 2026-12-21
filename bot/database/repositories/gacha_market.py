import json

from database.connection import DatabaseConnection
from database.repositories.gacha_trades import CARD_COLUMNS, _move, _pay

# Ventes encore valables : le vendeur a toujours le perso (sinon échangé, fusionné… : vente caduque)
STALE = """DELETE FROM GachaMarket m WHERE m.GuildId = $1 AND NOT EXISTS (
    SELECT 1 FROM GachaCards c WHERE c.GuildId = m.GuildId AND c.CharacterId = m.CharacterId AND c.UserId = m.SellerId)"""


class GachaMarketRepository(DatabaseConnection):
    """Marché : mettre un perso en vente à prix fixe, retirer la vente, acheter en un clic."""

    async def sell_gacha_card(self, guild_id: int, seller_id: int, character_id: int, price: int) -> bool:
        """Met en vente (ou change le prix) ; False si le vendeur n'a pas ce perso."""
        query = """INSERT INTO GachaMarket (GuildId, CharacterId, SellerId, Price)
                   SELECT GuildId, CharacterId, UserId, $4 FROM GachaCards
                   WHERE GuildId = $1 AND UserId = $2 AND CharacterId = $3
                   ON CONFLICT (GuildId, CharacterId)
                   DO UPDATE SET SellerId = EXCLUDED.SellerId, Price = EXCLUDED.Price, ListedAt = NOW()
                   RETURNING CharacterId"""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, seller_id, character_id, price) is not None

    async def cancel_gacha_sale(self, guild_id: int, seller_id: int, character_id: int) -> bool:
        query = "DELETE FROM GachaMarket WHERE GuildId = $1 AND SellerId = $2 AND CharacterId = $3 RETURNING Price"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, seller_id, character_id) is not None

    async def gacha_market(self, guild_id: int, search: str = "", seller_id: int | None = None) -> list[dict]:
        """Les ventes valables, les plus récentes d'abord (`search` : nom ou anime ; `seller_id` : les siennes)."""
        query = """SELECT m.CharacterId, m.SellerId, m.Price, m.ListedAt, c.Name, c.Anime, c.Image, c.Rarity,
                          c.PopularityRank
                   FROM GachaMarket m JOIN GachaCards c
                     ON c.GuildId = m.GuildId AND c.CharacterId = m.CharacterId AND c.UserId = m.SellerId
                   WHERE m.GuildId = $1 AND (c.Name ILIKE '%' || $2 || '%' OR c.Anime ILIKE '%' || $2 || '%')
                     AND ($3::bigint IS NULL OR m.SellerId = $3)
                   ORDER BY m.ListedAt DESC"""
        async with self._get_pool().acquire() as connection:
            await connection.execute(STALE, guild_id)
            return [dict(row) for row in await connection.fetch(query, guild_id, search, seller_id)]

    async def buy_gacha_card(self, guild_id: int, buyer_id: int, character_id: int,
                             expected_price: int | None = None) -> dict:
        """Achat tout ou rien. `status` : ok, gone (plus en vente), price (le prix a changé), own (sa
        propre vente), poor (pas assez de pièces). Avec `seller`, `price` et `card` si ok."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                sale = await connection.fetchrow(
                    "SELECT SellerId, Price FROM GachaMarket WHERE GuildId = $1 AND CharacterId = $2 FOR UPDATE",
                    guild_id, character_id)
                if sale is None:
                    return {"status": "gone"}
                if expected_price is not None and sale["price"] != expected_price:
                    return {"status": "price", "price": sale["price"]}
                if sale["sellerid"] == buyer_id:
                    return {"status": "own"}
                card = await connection.fetchrow(
                    f"SELECT {CARD_COLUMNS} FROM GachaCards WHERE GuildId = $1 AND UserId = $2 "
                    "AND CharacterId = $3 FOR UPDATE", guild_id, sale["sellerid"], character_id)
                if card is None:
                    await connection.execute(
                        "DELETE FROM GachaMarket WHERE GuildId = $1 AND CharacterId = $2", guild_id, character_id)
                    return {"status": "gone"}
                if not await _pay(connection, guild_id, buyer_id, sale["sellerid"], sale["price"]):
                    return {"status": "poor", "price": sale["price"]}
                await _move(connection, guild_id, sale["sellerid"], buyer_id, card)
                await connection.execute(
                    "DELETE FROM GachaMarket WHERE GuildId = $1 AND CharacterId = $2", guild_id, character_id)
        return {"status": "ok", "seller": sale["sellerid"], "price": sale["price"], "card": dict(card)}

    async def gacha_value_ranking(self, guild_id: int, points: dict[str, int], limit: int = 10) -> list[dict]:
        """Classement « valeur de collection » : somme des points de rareté de chaque membre."""
        query = """SELECT c.UserId, SUM(COALESCE((($2::jsonb) ->> c.Rarity)::int, 1))::int AS value,
                          COUNT(*)::int AS cards
                   FROM GachaCards c WHERE c.GuildId = $1
                   GROUP BY c.UserId ORDER BY value DESC, cards DESC, c.UserId LIMIT $3"""
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, json.dumps(points), limit)]

    async def gacha_trio_ranking(self, guild_id: int, limit: int = 10) -> list[dict]:
        """Classement des trios légendaires réunis (chacun compte une fois, même échangé depuis)."""
        query = """SELECT UserId, COUNT(*)::int AS trios, ARRAY_AGG(Anime ORDER BY At) AS animes
                   FROM GachaTrios WHERE GuildId = $1 GROUP BY UserId ORDER BY trios DESC, MIN(At), UserId LIMIT $2"""
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, limit)]
