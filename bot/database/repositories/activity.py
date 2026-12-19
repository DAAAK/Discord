from datetime import datetime

from database.connection import DatabaseConnection

KEEP_DAYS = 400  # un peu plus d'un an d'historique


class ActivityRepository(DatabaseConnection):
    """Statistiques du serveur : compteurs par heure (messages, minutes en vocal, arrivées, départs)."""

    async def add_activity(self, rows: list[tuple[int, datetime, int, int, int, int]]) -> None:
        """rows : (guild_id, heure, messages, minutes de vocal, arrivées, départs), ajoutés aux compteurs."""
        query = """
            INSERT INTO ServerActivity (GuildId, Bucket, Messages, VoiceMinutes, Joins, Leaves)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (GuildId, Bucket) DO UPDATE SET
                Messages = ServerActivity.Messages + EXCLUDED.Messages,
                VoiceMinutes = ServerActivity.VoiceMinutes + EXCLUDED.VoiceMinutes,
                Joins = ServerActivity.Joins + EXCLUDED.Joins,
                Leaves = ServerActivity.Leaves + EXCLUDED.Leaves
        """

        async with self._get_pool().acquire() as connection:
            await connection.executemany(query, rows)

    async def prune_activity(self) -> None:
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "DELETE FROM ServerActivity WHERE Bucket < NOW() - make_interval(days => $1)", KEEP_DAYS
            )

    async def add_quiz_win(self, guild_id: int, user_id: int) -> int:
        """Une bonne réponse de plus au quiz ; retourne le total du membre."""
        query = """
            INSERT INTO QuizWins (GuildId, UserId, Wins) VALUES ($1, $2, 1)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET Wins = QuizWins.Wins + 1
            RETURNING Wins
        """

        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id)
