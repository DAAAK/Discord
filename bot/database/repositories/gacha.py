from datetime import datetime

from database.connection import DatabaseConnection

# Ajoute un perso (ou un exemplaire de plus) ; retourne le nombre d'exemplaires
ADD_CARD = """
    INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Anime, Image, Rarity, PopularityRank)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    ON CONFLICT (GuildId, UserId, CharacterId) DO UPDATE SET
        Copies = GachaCards.Copies + 1, Name = EXCLUDED.Name, Anime = EXCLUDED.Anime,
        Image = EXCLUDED.Image, Rarity = EXCLUDED.Rarity, PopularityRank = EXCLUDED.PopularityRank
    RETURNING Copies
"""


class GachaRepository(DatabaseConnection):
    """Gacha : délai entre deux tirages et collection de persos, par membre et par serveur."""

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

    async def add_gacha_card(self, guild_id: int, user_id: int, card: dict) -> int:
        """Ajoute le perso à la collection ; retourne le nombre d'exemplaires (2 et plus : doublon)."""

        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(
                ADD_CARD, guild_id, user_id, card["id"], card["name"], card["anime"], card["image"],
                card["rarity"], card["rank"],
            )

    async def get_gacha_collection(self, guild_id: int, user_id: int) -> list[dict]:
        """Les persos d'un membre, du plus populaire (le plus rare) au moins populaire."""
        query = """
            SELECT CharacterId, Name, Anime, Rarity, PopularityRank, Copies FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 ORDER BY PopularityRank
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id)

        return [dict(row) for row in rows]
