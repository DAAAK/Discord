import json

from database.repositories.gacha_tiers import GachaTiersRepository


class GachaAnimesRepository(GachaTiersRepository):
    """Collections par anime : affiche et trio de chaque anime (cache AniList), trios récompensés
    (et, par GachaTiersRepository, les paliers de collection)."""

    async def get_gacha_anime(self, anime: str) -> dict | None:
        query = "SELECT Anime, Cover, Trio FROM GachaAnimes WHERE Anime = $1"
        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, anime)
        return None if row is None else {"anime": row["anime"], "cover": row["cover"], "trio": json.loads(row["trio"])}

    async def save_gacha_anime(self, anime: str, cover: str | None, trio: list[dict]) -> None:
        query = """INSERT INTO GachaAnimes (Anime, Cover, Trio) VALUES ($1, $2, $3::jsonb)
                   ON CONFLICT (Anime) DO UPDATE SET Cover = $2, Trio = $3::jsonb, UpdatedAt = NOW()"""
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, anime, cover, json.dumps(trio))

    async def missing_gacha_animes(self, limit: int) -> list[tuple[str, int]]:
        """Animes des cartes sans affiche ni trio en cache : (anime, un perso de cet anime)."""
        query = """SELECT c.Anime, MIN(c.CharacterId) AS character FROM GachaCards c
                   LEFT JOIN GachaAnimes a ON a.Anime = c.Anime
                   WHERE c.Anime IS NOT NULL AND a.Anime IS NULL GROUP BY c.Anime LIMIT $1"""
        async with self._get_pool().acquire() as connection:
            return [(row["anime"], row["character"]) for row in await connection.fetch(query, limit)]

    async def gacha_anime_counts(self, guild_id: int, user_id: int) -> list[tuple[str, int]]:
        """(anime, nombre de persos) d'un membre, du plus fourni au moins fourni."""
        query = """SELECT Anime, COUNT(*)::int AS n FROM GachaCards
                   WHERE GuildId = $1 AND UserId = $2 AND Anime IS NOT NULL
                   GROUP BY Anime ORDER BY n DESC, Anime"""
        async with self._get_pool().acquire() as connection:
            return [(row["anime"], row["n"]) for row in await connection.fetch(query, guild_id, user_id)]

    async def gacha_anime_cards(self, guild_id: int, anime: str) -> list[dict]:
        """Toutes les cartes de cet anime sur le serveur, avec leur propriétaire."""
        query = """SELECT UserId, CharacterId, Name, Anime, Image, Rarity, PopularityRank FROM GachaCards
                   WHERE GuildId = $1 AND LOWER(Anime) = LOWER($2) ORDER BY PopularityRank"""
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, anime)]

    async def gacha_trios(self, guild_id: int, user_id: int) -> set[str]:
        query = "SELECT Anime FROM GachaTrios WHERE GuildId = $1 AND UserId = $2"
        async with self._get_pool().acquire() as connection:
            return {row["anime"] for row in await connection.fetch(query, guild_id, user_id)}

    async def record_gacha_trio(self, guild_id: int, user_id: int, anime: str) -> bool:
        """True la première fois seulement : le bonus du trio ne se gagne qu'une fois par anime."""
        query = """INSERT INTO GachaTrios (GuildId, UserId, Anime) VALUES ($1, $2, $3)
                   ON CONFLICT DO NOTHING RETURNING Anime"""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, anime) is not None
