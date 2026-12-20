from datetime import datetime, timedelta

from database.connection import DatabaseConnection
from database.repositories.economy import ENSURE

SPIN_HOURS = 20  # /roue : un tour gratuit toutes les 20 h, comme /daily


class BonusRepository(DatabaseConnection):
    """Tours de /roue (gratuit du jour et tours achetés), charges « Double ou rien », lancers /gacha gratuits."""

    async def take_spin(self, guild_id: int, user_id: int) -> tuple[bool, int] | datetime:
        """Prend un tour : (gratuit ?, tours achetés restants), ou l'heure du prochain tour gratuit
        si le membre n'a plus de tour. Le tour gratuit passe avant les tours achetés."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                row = await connection.fetchrow(
                    "SELECT LastSpin, Spins, NOW() AS now FROM Wallets WHERE GuildId = $1 AND UserId = $2 FOR UPDATE",
                    guild_id, user_id,
                )
                last, now, spins = row["lastspin"], row["now"], row["spins"]
                free = last is None or now - last >= timedelta(hours=SPIN_HOURS)
                if not free and spins <= 0:
                    return last + timedelta(hours=SPIN_HOURS)
                await connection.execute(
                    "UPDATE Wallets SET LastSpin = CASE WHEN $3 THEN $4 ELSE LastSpin END, Spins = Spins - $5 "
                    "WHERE GuildId = $1 AND UserId = $2", guild_id, user_id, free, now, 0 if free else 1,
                )
                return free, spins - (0 if free else 1)

    async def _add(self, column: str, guild_id: int, user_id: int, count: int) -> int:
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                return await connection.fetchval(
                    f"UPDATE Wallets SET {column} = {column} + $3 WHERE GuildId = $1 AND UserId = $2 "
                    f"RETURNING {column}", guild_id, user_id, count,
                )

    async def add_spins(self, guild_id: int, user_id: int, count: int) -> int:
        """Tours de roue achetés en réserve ; retourne le total."""
        return await self._add("Spins", guild_id, user_id, count)

    async def add_double_wins(self, guild_id: int, user_id: int, count: int) -> int:
        """Charges « Double ou rien » en réserve ; retourne le total."""
        return await self._add("DoubleWins", guild_id, user_id, count)

    async def add_gacha_tickets(self, guild_id: int, user_id: int, count: int) -> int:
        """Lancers /gacha gratuits en réserve ; retourne le total."""
        return await self._add("GachaTickets", guild_id, user_id, count)

    async def _use(self, column: str, guild_id: int, user_id: int) -> int | None:
        """En utilise un ; retourne ce qui reste, ou None si le membre n'en avait pas."""
        query = f"""
            UPDATE Wallets SET {column} = {column} - 1
            WHERE GuildId = $1 AND UserId = $2 AND {column} > 0 RETURNING {column}
        """
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id)

    async def use_double_win(self, guild_id: int, user_id: int) -> bool:
        """Utilise une charge « Double ou rien » ; False si le membre n'en a pas."""
        return await self._use("DoubleWins", guild_id, user_id) is not None

    async def use_gacha_ticket(self, guild_id: int, user_id: int) -> int | None:
        """Utilise un lancer /gacha gratuit ; retourne ce qui reste, ou None s'il n'en avait pas."""
        return await self._use("GachaTickets", guild_id, user_id)
