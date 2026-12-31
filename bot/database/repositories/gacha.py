from datetime import datetime

from database.connection import DatabaseConnection

# Donne le perso s'il est encore libre sur ce serveur (gacha exclusif : un seul propriétaire)
CLAIM_CARD = """
    INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Anime, Image, Rarity, PopularityRank)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    ON CONFLICT (GuildId, CharacterId) DO NOTHING
    RETURNING CharacterId
"""


class GachaRepository(DatabaseConnection):
    """Gacha : tirages par période et collection de persos, par membre et par serveur (un perso n'a
    qu'un seul propriétaire par serveur)."""

    async def claim_gacha_roll(self, guild_id: int, user_id: int, cooldown_minutes: int,
                               rolls: int = 1) -> tuple[int | None, datetime]:
        """Réserve un des `rolls` tirages de la période (une seule requête : pas de tirage en trop en cliquant
        vite). La période commence au 1er tirage ; à la fin, tous les tirages reviennent.
        Retourne (tirages restants, heure de recharge) ; restants = None : plus de tirage, refusé."""
        query = """
            INSERT INTO GachaRolls AS r (GuildId, UserId, LastRollAt, Used) VALUES ($1, $2, NOW(), 1)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET
                Used = CASE WHEN r.LastRollAt <= NOW() - make_interval(mins => $3) THEN 1 ELSE r.Used + 1 END,
                LastRollAt = CASE WHEN r.LastRollAt <= NOW() - make_interval(mins => $3) THEN NOW()
                                  ELSE r.LastRollAt END
            WHERE r.LastRollAt <= NOW() - make_interval(mins => $3) OR r.Used < $4
            RETURNING Used, LastRollAt + make_interval(mins => $3) AS ResetAt
        """

        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id, cooldown_minutes, rolls)
            if row is not None:
                return rolls - row["used"], row["resetat"]

            return None, await connection.fetchval(
                "SELECT LastRollAt + make_interval(mins => $3) FROM GachaRolls WHERE GuildId = $1 AND UserId = $2",
                guild_id, user_id, cooldown_minutes,
            )

    async def release_gacha_roll(self, guild_id: int, user_id: int) -> None:
        """Rend un tirage (AniList n'a pas répondu : le membre peut réessayer tout de suite)."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "UPDATE GachaRolls SET Used = GREATEST(Used - 1, 0) WHERE GuildId = $1 AND UserId = $2",
                guild_id, user_id,
            )

    async def claim_gacha_card(self, guild_id: int, user_id: int, card: dict) -> bool:
        """Donne le perso au membre ; False s'il appartient déjà à quelqu'un (le premier qui clique gagne)."""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(
                CLAIM_CARD, guild_id, user_id, card["id"], card["name"], card["anime"], card["image"],
                card["rarity"], card["rank"],
            ) is not None

    async def get_gacha_collection(self, guild_id: int, user_id: int) -> list[dict]:
        """Les persos d'un membre, du plus populaire (le plus rare) au moins populaire."""
        query = """
            SELECT CharacterId, Name, Anime, Rarity, PopularityRank, Copies, Locked FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 ORDER BY PopularityRank
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id)

        return [dict(row) for row in rows]

    async def reset_gacha(self, guild_id: int, user_id: int | None = None) -> int:
        """Gacha à zéro pour un membre (ou tout le serveur si user_id est None) : persos, ventes au marché,
        trios et paliers récompensés, tirages et délai de claim. Retourne le nombre de membres qui avaient des persos."""
        where, values = ("GuildId = $1 AND UserId = $2", (guild_id, user_id)) if user_id else ("GuildId = $1", (guild_id,))
        market = where.replace("UserId", "SellerId")
        async with self._get_pool().acquire() as connection, connection.transaction():
            await connection.execute(f"DELETE FROM GachaMarket WHERE {market}", *values)
            rows = await connection.fetch(f"DELETE FROM GachaCards WHERE {where} RETURNING UserId", *values)
            for table in ("GachaTrios", "GachaAnimeTiers", "GachaRolls", "GachaClaims"):
                await connection.execute(f"DELETE FROM {table} WHERE {where}", *values)
        return len({row["userid"] for row in rows})
