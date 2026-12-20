from database.connection import DatabaseConnection

KEEP = 200  # morceaux gardés par serveur


class MusicHistoryRepository(DatabaseConnection):
    """Morceaux lancés dans le vocal, du plus récent au plus ancien (/history)."""

    async def add_music_history(self, guild_id: int, title: str, url: str | None, artist: str | None,
                                duration: int | None, requester_id: int | None, is_dj: bool) -> None:
        async with self._get_pool().acquire() as connection, connection.transaction():
            await connection.execute(
                "INSERT INTO MusicHistory (GuildId, Title, Url, Artist, Duration, RequesterId, IsDj) "
                "VALUES ($1, $2, $3, $4, $5, $6, $7)",
                guild_id, title[:300], url, (artist or "")[:200] or None, duration, requester_id, is_dj,
            )
            await connection.execute(
                "DELETE FROM MusicHistory WHERE GuildId = $1 AND Id NOT IN "
                "(SELECT Id FROM MusicHistory WHERE GuildId = $1 ORDER BY Id DESC LIMIT $2)",
                guild_id, KEEP,
            )

    async def get_music_history(self, guild_id: int, limit: int = 100) -> list[dict]:
        query = """
            SELECT Title, Url, Artist, Duration, RequesterId, IsDj, PlayedAt FROM MusicHistory
            WHERE GuildId = $1 ORDER BY Id DESC LIMIT $2
        """
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, limit)]
