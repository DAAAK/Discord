from datetime import datetime, timedelta

from database.connection import DatabaseConnection

DAILY_HOURS = 20  # /daily : une fois toutes les 20 h (on peut le prendre un peu plus tôt chaque jour)
STREAK_HOURS = 48  # la série continue si le /daily précédent date de moins de 48 h

# Crée le portefeuille du membre s'il n'existe pas encore
ENSURE = "INSERT INTO Wallets (GuildId, UserId) VALUES ($1, $2) ON CONFLICT DO NOTHING"


class EconomyRepository(DatabaseConnection):
    """Monnaie du serveur : solde de chaque membre. Toute dépense vérifie le solde dans la même requête
    (deux clics rapides ne peuvent pas dépenser deux fois les mêmes pièces)."""

    async def get_balance(self, guild_id: int, user_id: int) -> int:
        async with self._get_pool().acquire() as connection:
            balance = await connection.fetchval(
                "SELECT Balance FROM Wallets WHERE GuildId = $1 AND UserId = $2", guild_id, user_id
            )
        return balance or 0

    async def add_coins(self, guild_id: int, user_id: int, amount: int) -> int:
        """Ajoute des pièces ; retourne le nouveau solde."""
        query = """
            INSERT INTO Wallets (GuildId, UserId, Balance) VALUES ($1, $2, $3)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET Balance = Wallets.Balance + EXCLUDED.Balance
            RETURNING Balance
        """
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, amount)

    async def take_coins(self, guild_id: int, user_id: int, amount: int) -> int | None:
        """Retire des pièces ; retourne le nouveau solde, ou None si le membre n'en a pas assez."""
        query = """
            UPDATE Wallets SET Balance = Balance - $3
            WHERE GuildId = $1 AND UserId = $2 AND Balance >= $3 RETURNING Balance
        """
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, amount)

    async def transfer_coins(self, guild_id: int, sender_id: int, receiver_id: int, amount: int) -> int | None:
        """/pay : tout ou rien. Retourne le nouveau solde de l'envoyeur, ou None s'il n'a pas assez."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                left = await connection.fetchval(
                    "UPDATE Wallets SET Balance = Balance - $3 WHERE GuildId = $1 AND UserId = $2 AND Balance >= $3 "
                    "RETURNING Balance", guild_id, sender_id, amount,
                )
                if left is None:
                    return None
                await connection.execute(
                    "INSERT INTO Wallets (GuildId, UserId, Balance) VALUES ($1, $2, $3) ON CONFLICT (GuildId, UserId) "
                    "DO UPDATE SET Balance = Wallets.Balance + EXCLUDED.Balance", guild_id, receiver_id, amount,
                )
                return left

    async def claim_daily(self, guild_id: int, user_id: int, base: int, bonus: int,
                          streak_max: int) -> tuple[int, int, int, bool, bool] | datetime:
        """/daily : (pièces gagnées, série, nouveau solde, bouclier utilisé, doublé), ou l'heure du prochain.
        Gain : base + bonus par jour de série au-delà du premier (série comptée jusqu'à streak_max).
        Un jour oublié (moins de 72 h) ne casse pas la série si le membre a un bouclier.
        /daily doublé acheté à la boutique : gain ×2."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                row = await connection.fetchrow(
                    "SELECT LastDaily, Streak, Shields, DoubleDailies, NOW() AS now FROM Wallets "
                    "WHERE GuildId = $1 AND UserId = $2 FOR UPDATE", guild_id, user_id,
                )
                last, now = row["lastdaily"], row["now"]
                hours = (now - last).total_seconds() / 3600 if last else None
                if hours is not None and hours < DAILY_HOURS:
                    return last + timedelta(hours=DAILY_HOURS)

                shield = hours is not None and STREAK_HOURS <= hours < STREAK_HOURS + 24 and row["shields"] > 0
                streak = row["streak"] + 1 if hours is not None and (hours < STREAK_HOURS or shield) else 1
                doubled = row["doubledailies"] > 0
                gained = (base + bonus * (min(streak, streak_max) - 1)) * (2 if doubled else 1)
                balance = await connection.fetchval(
                    "UPDATE Wallets SET Balance = Balance + $3, LastDaily = $4, Streak = $5, Shields = Shields - $6, "
                    "DoubleDailies = DoubleDailies - $7 WHERE GuildId = $1 AND UserId = $2 RETURNING Balance",
                    guild_id, user_id, gained, now, streak, int(shield), int(doubled),
                )
                return gained, streak, balance, shield, doubled
