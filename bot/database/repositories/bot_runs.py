from dataclasses import dataclass
from datetime import datetime

from database.connection import DatabaseConnection

LOOP_WINDOW = "10 minutes"


@dataclass
class StartReport:
    run_id: int
    recent_starts: int  # démarrages dans les 10 dernières minutes, celui-ci compris
    crashed_at: datetime | None = None  # début de l'exécution précédente, si elle ne s'est pas arrêtée proprement
    last_error: str | None = None


class BotRunsRepository(DatabaseConnection):
    """Démarrages / arrêts du bot (table BotRuns), pour prévenir le propriétaire d'un crash."""

    async def start_run(self) -> StartReport:
        async with self._get_pool().acquire() as connection, connection.transaction():
            previous = await connection.fetchrow(
                "SELECT StartedAt, StoppedAt, LastError FROM BotRuns ORDER BY Id DESC LIMIT 1"
            )
            run_id = await connection.fetchval("INSERT INTO BotRuns DEFAULT VALUES RETURNING Id")
            recent = await connection.fetchval(
                f"SELECT COUNT(*) FROM BotRuns WHERE StartedAt > NOW() - INTERVAL '{LOOP_WINDOW}'"
            )
            await connection.execute("DELETE FROM BotRuns WHERE StartedAt < NOW() - INTERVAL '30 days'")

        report = StartReport(run_id=run_id, recent_starts=recent)

        if previous is not None and previous["stoppedat"] is None:
            report.crashed_at, report.last_error = previous["startedat"], previous["lasterror"]

        return report

    async def stop_run(self, run_id: int) -> None:
        async with self._get_pool().acquire() as connection:
            await connection.execute("UPDATE BotRuns SET StoppedAt = NOW() WHERE Id = $1", run_id)

    async def record_run_error(self, run_id: int, error: str) -> None:
        async with self._get_pool().acquire() as connection:
            await connection.execute("UPDATE BotRuns SET LastError = $2 WHERE Id = $1", run_id, error[:2000])
