from datetime import datetime

from database.connection import DatabaseConnection


class GodsRepository(DatabaseConnection):
    """/dieu : le dieu suivi par chaque membre (module Krosmoz)."""

    async def get_god(self, guild_id: int, user_id: int) -> tuple[str, datetime] | None:
        """(dieu, date du choix), ou None si le membre n'a pas encore choisi."""
        query = "SELECT God, ChosenAt FROM GodFollowers WHERE GuildId = $1 AND UserId = $2"
        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id)
        return (row["god"], row["chosenat"]) if row else None

    async def choose_god(self, guild_id: int, user_id: int, god: str, change_days: int) -> datetime | None:
        """Devient disciple de `god`. None si c'est fait, sinon la date à partir de laquelle le membre
        pourra changer (un changement par `change_days` jours ; le premier choix est libre)."""
        query = """
            INSERT INTO GodFollowers (GuildId, UserId, God) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET God = $3, ChosenAt = NOW()
            WHERE GodFollowers.ChosenAt <= NOW() - make_interval(days => $4) OR GodFollowers.God = $3
            RETURNING God
        """
        async with self._get_pool().acquire() as connection:
            if await connection.fetchval(query, guild_id, user_id, god, change_days) is not None:
                return None
            return await connection.fetchval(
                "SELECT ChosenAt + make_interval(days => $3) FROM GodFollowers WHERE GuildId = $1 AND UserId = $2",
                guild_id, user_id, change_days,
            )

    async def god_counts(self, guild_id: int) -> dict[str, int]:
        """Nombre de disciples de chaque dieu sur le serveur."""
        query = "SELECT God, COUNT(*) AS n FROM GodFollowers WHERE GuildId = $1 GROUP BY God"
        async with self._get_pool().acquire() as connection:
            return {row["god"]: row["n"] for row in await connection.fetch(query, guild_id)}
