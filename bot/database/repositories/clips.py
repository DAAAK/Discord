from database.connection import DatabaseConnection


class ClipsRepository(DatabaseConnection):
    """Clips Medal postés : combien aujourd'hui (limite par jour), et l'enregistrement d'un post."""

    async def clips_today(self, guild_id: int, user_id: int) -> int:
        query = "SELECT COUNT(*) FROM ClipPosts WHERE GuildId = $1 AND UserId = $2 AND PostedAt >= CURRENT_DATE"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id)

    async def record_clip(self, guild_id: int, user_id: int, source_url: str, message_id: int) -> None:
        query = "INSERT INTO ClipPosts (GuildId, UserId, SourceUrl, MessageId) VALUES ($1, $2, $3, $4)"
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, user_id, source_url, message_id)
