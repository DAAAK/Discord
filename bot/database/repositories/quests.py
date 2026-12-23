import json

from database.connection import DatabaseConnection


class QuestsRepository(DatabaseConnection):
    """Quêtes du jour et de la semaine : avancée de chaque membre (une ligne par membre, période et quête)."""

    async def advance_quest(self, guild_id: int, user_id: int, period: str, quest: str, amount: int,
                            target: int) -> bool:
        """Ajoute `amount` à la quête (sans dépasser `target`). True seulement au moment où elle est terminée :
        une quête déjà finie ne bouge plus, et deux appels en même temps ne la valident qu'une fois."""
        query = """
            INSERT INTO QuestProgress (GuildId, UserId, Period, Quest, Progress, DoneAt)
            VALUES ($1, $2, $3, $4, LEAST($5::int, $6::int), CASE WHEN $5::int >= $6::int THEN NOW() END)
            ON CONFLICT (GuildId, UserId, Period, Quest) DO UPDATE SET
                Progress = LEAST(QuestProgress.Progress + $5::int, $6::int),
                DoneAt = CASE WHEN QuestProgress.Progress + $5::int >= $6::int THEN NOW() END,
                UpdatedAt = NOW()
            WHERE QuestProgress.DoneAt IS NULL
            RETURNING DoneAt IS NOT NULL
        """
        async with self._get_pool().acquire() as connection:
            return bool(await connection.fetchval(query, guild_id, user_id, period, quest, amount, target))

    async def quest_progress(self, guild_id: int, user_id: int, periods: list[str]) -> dict[tuple[str, str], tuple[int, bool]]:
        """{(période, quête): (avancée, terminée)} pour ces périodes."""
        query = """SELECT Period, Quest, Progress, DoneAt IS NOT NULL AS done FROM QuestProgress
                   WHERE GuildId = $1 AND UserId = $2 AND Period = ANY($3::text[])"""
        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id, periods)
        return {(row["period"], row["quest"]): (row["progress"], row["done"]) for row in rows}

    async def fix_quest_picks(self, guild_id: int, period: str, picks: list[dict]) -> list[dict]:
        """Enregistre les quêtes tirées pour cette période si ce n'est pas déjà fait, et renvoie celles qui
        sont enregistrées ([{key, target}]) : une fois tirées, elles ne changent plus jusqu'à la fin de la période."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "INSERT INTO QuestPicks (GuildId, Period, Quests) VALUES ($1, $2, $3::jsonb) ON CONFLICT DO NOTHING",
                guild_id, period, json.dumps(picks))
            saved = await connection.fetchval("SELECT Quests FROM QuestPicks WHERE GuildId = $1 AND Period = $2",
                                              guild_id, period)
        return json.loads(saved)

    async def prune_quests(self, days: int = 21) -> None:
        """Les vieilles périodes ne servent plus à rien."""
        async with self._get_pool().acquire() as connection:
            await connection.execute("DELETE FROM QuestProgress WHERE UpdatedAt < NOW() - make_interval(days => $1)", days)
            await connection.execute("DELETE FROM QuestPicks WHERE CreatedAt < NOW() - make_interval(days => $1)", days)
