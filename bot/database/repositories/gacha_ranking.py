from database.connection import DatabaseConnection


class GachaRankingRepository(DatabaseConnection):
    """Copie du classement AniList des cartes du gacha (rang → perso), pour chercher une carte."""

    async def stale_ranking_pages(self, size: int, last_rank: int, max_age_hours: int) -> list[int]:
        """Pages de `size` rangs à (re)charger : incomplètes ou plus vieilles que `max_age_hours`."""
        query = """SELECT p FROM generate_series(0, $2::int / $1::int - 1) AS p
                   LEFT JOIN GachaRanking r ON (r.Rank - 1) / $1::int = p
                        AND r.UpdatedAt > NOW() - make_interval(hours => $3::int)
                   GROUP BY p HAVING COUNT(r.Rank) < $1::int ORDER BY p"""
        async with self._get_pool().acquire() as connection:
            return [row["p"] for row in await connection.fetch(query, size, last_rank, max_age_hours)]

    async def save_ranking(self, first_rank: int, characters: list) -> None:
        query = """INSERT INTO GachaRanking (Rank, CharacterId, Name, Anime, Image, Url) VALUES ($1, $2, $3, $4, $5, $6)
                   ON CONFLICT (Rank) DO UPDATE SET CharacterId = $2, Name = $3, Anime = $4, Image = $5, Url = $6,
                   UpdatedAt = NOW()"""
        rows = [(rank, c.id, c.name, c.anime, c.image, c.url) for rank, c in enumerate(characters, start=first_rank)]
        async with self._get_pool().acquire() as connection:
            await connection.executemany(query, rows)

    async def sync_card_animes(self) -> int:
        """Recopie sur les cartes possédées l'anime de la copie du classement (le plus récent de chaque perso) :
        corrige les cartes tirées avec un ancien anime (ex. un caméo). Renvoie le nombre de cartes changées."""
        query = """UPDATE GachaCards c SET Anime = r.Anime
                   FROM (SELECT DISTINCT ON (CharacterId) CharacterId, Anime FROM GachaRanking
                         ORDER BY CharacterId, UpdatedAt DESC) r
                   WHERE c.CharacterId = r.CharacterId AND r.Anime IS NOT NULL AND c.Anime IS DISTINCT FROM r.Anime"""
        async with self._get_pool().acquire() as connection:
            return int((await connection.execute(query)).split()[-1])

    async def ranking_trio(self, anime: str) -> list[dict]:
        """Les 3 persos les mieux classés de cet anime dans la copie du classement : [{id, name, image}]."""
        query = """SELECT CharacterId AS id, Name AS name, Image AS image FROM (
                       SELECT DISTINCT ON (CharacterId) Rank, CharacterId, Name, Image, Anime FROM GachaRanking
                       ORDER BY CharacterId, UpdatedAt DESC) r
                   WHERE Anime = $1 ORDER BY Rank LIMIT 3"""
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, anime)]

    async def sync_anime_trios(self) -> int:
        """Refait le trio de chaque anime en cache depuis la copie du classement (les 3 mieux classés, aucun s'il y
        en a moins de 3 dans le gacha). Renvoie le nombre d'animes changés."""
        query = """WITH latest AS (SELECT DISTINCT ON (CharacterId) Rank, CharacterId, Name, Image, Anime
                                   FROM GachaRanking ORDER BY CharacterId, UpdatedAt DESC),
                   trios AS (SELECT a.Anime, CASE WHEN COUNT(r.id) = 3 THEN jsonb_agg(jsonb_build_object(
                                 'id', r.id, 'name', r.name, 'image', r.image) ORDER BY r.rank) ELSE '[]'::jsonb END AS trio
                             FROM GachaAnimes a LEFT JOIN LATERAL (
                                 SELECT CharacterId AS id, Name AS name, Image AS image, Rank AS rank FROM latest
                                 WHERE latest.Anime = a.Anime ORDER BY Rank LIMIT 3) r ON TRUE
                             GROUP BY a.Anime)
                   UPDATE GachaAnimes a SET Trio = trios.trio, UpdatedAt = NOW() FROM trios
                   WHERE a.Anime = trios.Anime AND a.Trio IS DISTINCT FROM trios.trio"""
        async with self._get_pool().acquire() as connection:
            return int((await connection.execute(query)).split()[-1])

    async def stored_animes(self) -> list[str]:
        """Tous les animes des cartes possédées et de la copie du classement."""
        query = "SELECT Anime FROM GachaCards WHERE Anime IS NOT NULL UNION SELECT Anime FROM GachaRanking WHERE Anime IS NOT NULL"
        async with self._get_pool().acquire() as connection:
            return [row["anime"] for row in await connection.fetch(query)]

    async def rename_animes(self, renames: dict[str, str]) -> int:
        """Renomme ces animes (ancien → nouveau) sur les cartes et dans la copie ; renvoie le nombre de cartes changées."""
        changed = 0
        async with self._get_pool().acquire() as connection, connection.transaction():
            for old, new in renames.items():
                changed += int((await connection.execute("UPDATE GachaCards SET Anime = $2 WHERE Anime = $1", old, new)).split()[-1])
                await connection.execute("UPDATE GachaRanking SET Anime = $2 WHERE Anime = $1", old, new)
        return changed

    async def ranking_count(self) -> int:
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval("SELECT COUNT(*)::int FROM GachaRanking")

    async def search_ranking(self, text: str, limit: int) -> list[dict]:
        """Cartes dont le nom ou l'anime contient chaque mot de `text`, de la meilleure à la moins bonne.
        Un perso qui a changé de rang depuis la dernière mise à jour n'apparaît qu'une fois (son rang le plus récent)."""
        words = [word.replace("\\", "").replace("%", "").replace("_", "") for word in text.split()]
        words = [f"%{word}%" for word in words if word][:6]
        if not words:
            return []
        query = f"""SELECT * FROM (
                        SELECT DISTINCT ON (CharacterId) Rank, CharacterId, Name, Anime, Image, Url FROM GachaRanking
                        WHERE {" AND ".join(f"(Name ILIKE ${i} OR Anime ILIKE ${i})" for i in range(1, len(words) + 1))}
                        ORDER BY CharacterId, UpdatedAt DESC
                    ) found ORDER BY Rank LIMIT {int(limit)}"""
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, *words)]
