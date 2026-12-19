from datetime import datetime

from database.connection import DatabaseConnection
from database.repositories.economy import ENSURE


def boost_query(table: str) -> str:
    """Ajoute un boost (XPBoosts ou CoinBoosts) : un boost déjà actif est prolongé, et le plus fort
    des deux multiplicateurs est gardé. Retourne la fin du boost."""
    return f"""
        INSERT INTO {table} (GuildId, UserId, Multiplier, ExpiresAt)
        VALUES ($1, $2, $3, NOW() + make_interval(hours => $4))
        ON CONFLICT (GuildId, UserId) DO UPDATE SET
            Multiplier = CASE WHEN {table}.ExpiresAt > NOW()
                              THEN GREATEST({table}.Multiplier, EXCLUDED.Multiplier) ELSE EXCLUDED.Multiplier END,
            ExpiresAt = GREATEST({table}.ExpiresAt, NOW()) + make_interval(hours => $4)
        RETURNING ExpiresAt
    """


class PerksRepository(DatabaseConnection):
    """Effets achetés à la boutique : boost d'XP, boucliers de série, couleur et crime personnalisés."""

    async def add_xp_boost(self, guild_id: int, user_id: int, multiplier: int, hours: int) -> datetime:
        """Boost d'XP (multiplicateur en %, 200 = ×2). Retourne la fin du boost."""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(boost_query("XPBoosts"), guild_id, user_id, multiplier, hours)

    async def get_xp_multiplier(self, guild_id: int, user_id: int) -> int:
        """Multiplicateur d'XP en cours, en % (100 : pas de boost)."""
        query = "SELECT Multiplier FROM XPBoosts WHERE GuildId = $1 AND UserId = $2 AND ExpiresAt > NOW()"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id) or 100

    async def add_streak_shield(self, guild_id: int, user_id: int) -> int:
        """Un bouclier de série de plus ; retourne le nombre de boucliers."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                return await connection.fetchval(
                    "UPDATE Wallets SET Shields = Shields + 1 WHERE GuildId = $1 AND UserId = $2 RETURNING Shields",
                    guild_id, user_id,
                )

    async def get_perks(self, guild_id: int, user_id: int) -> dict:
        """{"colorroleid": …, "crime": …, "goldposter": …} (None / False si rien d'acheté)."""
        query = "SELECT ColorRoleId, Crime, GoldPoster FROM MemberPerks WHERE GuildId = $1 AND UserId = $2"
        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id)
        return dict(row) if row else {"colorroleid": None, "crime": None, "goldposter": False}

    async def set_color_role(self, guild_id: int, user_id: int, role_id: int) -> None:
        query = """
            INSERT INTO MemberPerks (GuildId, UserId, ColorRoleId) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET ColorRoleId = EXCLUDED.ColorRoleId
        """
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, user_id, role_id)

    async def set_crime(self, guild_id: int, user_id: int, crime: str | None) -> None:
        """Crime affiché sur l'affiche WANTED (None : retour au crime tiré au hasard)."""
        query = """
            INSERT INTO MemberPerks (GuildId, UserId, Crime) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET Crime = EXCLUDED.Crime
        """
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, user_id, crime)
