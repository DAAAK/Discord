from datetime import datetime

from database.connection import DatabaseConnection
from database.repositories.bonus import SPIN_HOURS
from database.repositories.economy import DAILY_HOURS


class TimersRepository(DatabaseConnection):
    """/claim et /timers : quand chaque chose redevient disponible pour un membre (rien n'est réservé)."""

    async def member_timers(self, guild_id: int, user_id: int, roll_minutes: int, claim_minutes: int) -> dict:
        """used : tirages /gacha déjà pris dans la période en cours ; roll_reset, next_claim, next_daily, next_spin :
        heure où ça revient, ou None si c'est déjà disponible ; tickets, spins : lancers gratuits et tours achetés."""
        query = """
            SELECT
              (SELECT Used FROM GachaRolls r WHERE r.GuildId = $1 AND r.UserId = $2
                 AND r.LastRollAt > NOW() - make_interval(mins => $3)) AS used,
              (SELECT LastRollAt + make_interval(mins => $3) FROM GachaRolls r WHERE r.GuildId = $1 AND r.UserId = $2
                 AND r.LastRollAt > NOW() - make_interval(mins => $3)) AS roll_reset,
              (SELECT LastClaimAt + make_interval(mins => $4) FROM GachaClaims c WHERE c.GuildId = $1
                 AND c.UserId = $2 AND c.LastClaimAt + make_interval(mins => $4) > NOW()) AS next_claim,
              (SELECT LastDaily + make_interval(hours => $5) FROM Wallets w WHERE w.GuildId = $1 AND w.UserId = $2
                 AND w.LastDaily + make_interval(hours => $5) > NOW()) AS next_daily,
              (SELECT LastSpin + make_interval(hours => $6) FROM Wallets w WHERE w.GuildId = $1 AND w.UserId = $2
                 AND w.LastSpin + make_interval(hours => $6) > NOW()) AS next_spin,
              (SELECT GachaTickets FROM Wallets w WHERE w.GuildId = $1 AND w.UserId = $2) AS tickets,
              (SELECT Spins FROM Wallets w WHERE w.GuildId = $1 AND w.UserId = $2) AS spins
        """
        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id, roll_minutes, claim_minutes, DAILY_HOURS, SPIN_HOURS)
        timers: dict[str, int | datetime | None] = dict(row)
        timers.update(used=row["used"] or 0, tickets=row["tickets"] or 0, spins=row["spins"] or 0)
        return timers
