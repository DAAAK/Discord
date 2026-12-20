from database.connection import DatabaseConnection
from database.repositories.economy import ENSURE


class EconomyGamesRepository(DatabaseConnection):
    """Économie : gains des jeux (plafonnés par jour), classement et fiche d'un membre."""

    async def earn_game_coins(self, guild_id: int, user_id: int, amount: int, daily_cap: int) -> int:
        """Ajoute un gain de jeu (quiz, pendu, blind test…) sans dépasser `daily_cap` pièces par jour
        (0 : pas de plafond). Retourne les pièces vraiment ajoutées (0 si le plafond est atteint)."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                await connection.execute(ENSURE, guild_id, user_id)
                row = await connection.fetchrow(
                    "SELECT GameDay = CURRENT_DATE AS today, GameEarned FROM Wallets "
                    "WHERE GuildId = $1 AND UserId = $2 FOR UPDATE",
                    guild_id, user_id,
                )
                earned_today = row["gameearned"] if row["today"] else 0
                gained = amount if daily_cap <= 0 else max(0, min(amount, daily_cap - earned_today))

                await connection.execute(
                    "UPDATE Wallets SET Balance = Balance + $3, GameDay = CURRENT_DATE, GameEarned = $4 "
                    "WHERE GuildId = $1 AND UserId = $2",
                    guild_id, user_id, gained, earned_today + gained,
                )
                return gained

    async def get_wallet(self, guild_id: int, user_id: int) -> dict:
        """Solde, place au classement des plus riches (None : aucune pièce), série de /daily et boucliers."""
        query = """
            SELECT Balance, Streak, LastDaily, Shields, DoubleDailies, Spins, DoubleWins, GachaTickets,
                   (SELECT COUNT(*)::int + 1 FROM Wallets o WHERE o.GuildId = w.GuildId
                      AND (o.Balance, -o.UserId) > (w.Balance, -w.UserId)) AS rank
            FROM Wallets w WHERE GuildId = $1 AND UserId = $2
        """
        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id)

        wallet = dict(row) if row else {"balance": 0, "streak": 0, "lastdaily": None, "shields": 0, "doubledailies": 0,
                                       "spins": 0, "doublewins": 0, "gachatickets": 0}
        if wallet["balance"] == 0:
            wallet["rank"] = None
        return wallet

    async def get_richest(self, guild_id: int, limit: int = 50) -> list[tuple[int, int]]:
        """(membre, solde), du plus riche au moins riche (sans les soldes à 0)."""
        query = """
            SELECT UserId, Balance FROM Wallets WHERE GuildId = $1 AND Balance > 0
            ORDER BY Balance DESC, UserId LIMIT $2
        """
        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, limit)
        return [(row["userid"], row["balance"]) for row in rows]
