from datetime import datetime

from database.connection import DatabaseConnection
from database.repositories.economy import ENSURE
from database.repositories.perks import boost_query


class PerksMoreRepository(DatabaseConnection):
    """Autres effets de la boutique : boost de pièces, /daily doublés, badges, affiche WANTED dorée."""

    async def add_coin_boost(self, guild_id: int, user_id: int, multiplier: int, hours: int) -> datetime:
        """Gains des jeux multipliés (et plafond du jour aussi). Retourne la fin du boost."""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(boost_query("CoinBoosts"), guild_id, user_id, multiplier, hours)

    async def get_coin_multiplier(self, guild_id: int, user_id: int) -> int:
        query = "SELECT Multiplier FROM CoinBoosts WHERE GuildId = $1 AND UserId = $2 AND ExpiresAt > NOW()"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id) or 100

    async def add_double_dailies(self, guild_id: int, user_id: int, count: int) -> int:
        """Les `count` prochains /daily rapportent le double ; retourne le nombre en réserve."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                return await connection.fetchval(
                    "UPDATE Wallets SET DoubleDailies = DoubleDailies + $3 WHERE GuildId = $1 AND UserId = $2 "
                    "RETURNING DoubleDailies", guild_id, user_id, count,
                )

    async def add_badge(self, guild_id: int, user_id: int, item_id: int, emoji: str, name: str) -> bool:
        """False si le membre a déjà ce badge."""
        query = """
            INSERT INTO MemberBadges (GuildId, UserId, ItemId, Emoji, Name) VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT DO NOTHING RETURNING ItemId
        """
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, item_id, emoji, name) is not None

    async def get_badges(self, guild_id: int, user_id: int) -> list[dict]:
        """Badges du membre, du plus ancien au plus récent : [{"itemid", "emoji", "name"}]."""
        query = "SELECT ItemId, Emoji, Name FROM MemberBadges WHERE GuildId = $1 AND UserId = $2 ORDER BY CreatedAt"
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, user_id)]

    async def set_gold_poster(self, guild_id: int, user_id: int) -> None:
        query = """
            INSERT INTO MemberPerks (GuildId, UserId, GoldPoster) VALUES ($1, $2, TRUE)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET GoldPoster = TRUE
        """
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, user_id)
