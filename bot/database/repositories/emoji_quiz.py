from database.connection import DatabaseConnection


class EmojiQuizRepository(DatabaseConnection):
    """/quiz-emoji : animes et suites d'emojis déjà sortis sur chaque serveur (pour varier)."""

    async def emoji_quiz_history(self, guild_id: int) -> list[tuple[str, str]]:
        """(titre, emojis), du plus récent au plus ancien."""
        query = "SELECT Title, Emojis FROM EmojiQuizHistory WHERE GuildId = $1 ORDER BY ShownAt DESC"
        async with self._get_pool().acquire() as connection:
            return [(row["title"], row["emojis"]) for row in await connection.fetch(query, guild_id)]

    async def record_emoji_quiz(self, guild_id: int, title: str, emojis: str) -> None:
        query = """
            INSERT INTO EmojiQuizHistory (GuildId, Title, Emojis) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, Title, Emojis) DO UPDATE SET ShownAt = NOW()
        """
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, title, emojis)
