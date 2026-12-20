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
    """Gacha : délai entre deux tirages et collection de persos, par membre et par serveur (un perso n'a
    qu'un seul propriétaire par serveur)."""

    async def claim_gacha_roll(self, guild_id: int, user_id: int, cooldown_minutes: int) -> datetime | None:
        """Réserve le tirage (en une seule requête : pas de double tirage en cliquant vite).
        Retourne None si c'est bon, sinon l'heure à laquelle le prochain tirage sera possible."""
        query = """
            INSERT INTO GachaRolls (GuildId, UserId, LastRollAt) VALUES ($1, $2, NOW())
            ON CONFLICT (GuildId, UserId) DO UPDATE SET LastRollAt = NOW()
            WHERE GachaRolls.LastRollAt <= NOW() - make_interval(mins => $3)
            RETURNING LastRollAt
        """

        async with self._get_pool().acquire() as connection:
            if await connection.fetchval(query, guild_id, user_id, cooldown_minutes) is not None:
                return None

            return await connection.fetchval(
                "SELECT LastRollAt + make_interval(mins => $3) FROM GachaRolls WHERE GuildId = $1 AND UserId = $2",
                guild_id, user_id, cooldown_minutes,
            )

    async def force_gacha_roll(self, guild_id: int, user_id: int) -> None:
        """Tirage payé en pièces : le délai repart de maintenant, même s'il n'était pas fini."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "INSERT INTO GachaRolls (GuildId, UserId, LastRollAt) VALUES ($1, $2, NOW()) "
                "ON CONFLICT (GuildId, UserId) DO UPDATE SET LastRollAt = NOW()", guild_id, user_id,
            )

    async def release_gacha_roll(self, guild_id: int, user_id: int) -> None:
        """Rend le tirage (AniList n'a pas répondu : le membre peut réessayer tout de suite)."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "UPDATE GachaRolls SET LastRollAt = 'epoch' WHERE GuildId = $1 AND UserId = $2", guild_id, user_id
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
            SELECT CharacterId, Name, Anime, Rarity, PopularityRank, Copies FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 ORDER BY PopularityRank
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id)

        return [dict(row) for row in rows]
