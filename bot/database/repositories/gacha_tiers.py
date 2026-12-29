from database.connection import DatabaseConnection


class GachaTiersRepository(DatabaseConnection):
    """Paliers de collection par anime : qui collectionne quoi, paliers déjà récompensés, persos libres d'un anime."""

    async def gacha_anime_count(self, guild_id: int, user_id: int, anime: str) -> int:
        query = "SELECT COUNT(*)::int FROM GachaCards WHERE GuildId = $1 AND UserId = $2 AND LOWER(Anime) = LOWER($3)"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, anime)

    async def gacha_anime_collectors(self, guild_id: int, anime: str, limit: int = 10) -> list[tuple[int, int]]:
        """(membre, nombre de persos de cet anime), du plus gros collectionneur au plus petit."""
        query = """SELECT UserId, COUNT(*)::int AS n FROM GachaCards WHERE GuildId = $1 AND LOWER(Anime) = LOWER($2)
                   GROUP BY UserId ORDER BY n DESC, MIN(FirstAt), UserId LIMIT $3"""
        async with self._get_pool().acquire() as connection:
            return [(row["userid"], row["n"]) for row in await connection.fetch(query, guild_id, anime, limit)]

    async def gacha_anime_leaders(self, guild_id: int, minimum: int) -> dict[str, tuple[int, int]]:
        """Pour chaque anime : (n°1, nombre de persos), seulement à partir de `minimum` persos (la couronne 👑)."""
        query = """SELECT DISTINCT ON (Anime) Anime, UserId, n FROM (
                       SELECT Anime, UserId, COUNT(*)::int AS n, MIN(FirstAt) AS first FROM GachaCards
                       WHERE GuildId = $1 AND Anime IS NOT NULL GROUP BY Anime, UserId) counts
                   WHERE n >= $2 ORDER BY Anime, n DESC, first, UserId"""
        async with self._get_pool().acquire() as connection:
            return {row["anime"]: (row["userid"], row["n"]) for row in await connection.fetch(query, guild_id, minimum)}

    async def gacha_tiers_reached(self, guild_id: int, user_id: int) -> set[tuple[str, str]]:
        """(anime, palier) déjà récompensés pour ce membre."""
        query = "SELECT Anime, Tier FROM GachaAnimeTiers WHERE GuildId = $1 AND UserId = $2"
        async with self._get_pool().acquire() as connection:
            return {(row["anime"], row["tier"]) for row in await connection.fetch(query, guild_id, user_id)}

    async def record_gacha_tier(self, guild_id: int, user_id: int, anime: str, tier: str) -> bool:
        """True la première fois seulement : la prime d'un palier ne se gagne qu'une fois par anime."""
        query = """INSERT INTO GachaAnimeTiers (GuildId, UserId, Anime, Tier) VALUES ($1, $2, $3, $4)
                   ON CONFLICT DO NOTHING RETURNING Tier"""
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, anime, tier) is not None

    async def free_anime_characters(self, guild_id: int, animes: list[str], first_rank: int, last_rank: int,
                                    limit: int = 20) -> list[dict]:
        """Persos de ces animes (classement AniList en base) entre ces rangs que personne n'a sur ce serveur, au hasard."""
        query = """SELECT r.Rank, r.CharacterId, r.Name, r.Anime, r.Image, r.Url FROM GachaRanking r
                   WHERE LOWER(r.Anime) = ANY($2::text[]) AND r.Rank BETWEEN $3 AND $4
                     AND NOT EXISTS (SELECT 1 FROM GachaCards c WHERE c.GuildId = $1 AND c.CharacterId = r.CharacterId)
                   ORDER BY random() LIMIT $5"""
        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, [anime.lower() for anime in animes], first_rank, last_rank, limit)
        return [dict(row) for row in rows]

    async def gacha_server_animes(self, guild_id: int) -> list[tuple[str, int]]:
        """(anime, persos pris sur le serveur), les plus collectionnés d'abord."""
        query = """SELECT Anime, COUNT(*)::int AS n FROM GachaCards WHERE GuildId = $1 AND Anime IS NOT NULL
                   GROUP BY Anime ORDER BY n DESC, Anime"""
        async with self._get_pool().acquire() as connection:
            return [(row["anime"], row["n"]) for row in await connection.fetch(query, guild_id)]
