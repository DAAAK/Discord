from database.connection import DatabaseConnection


class XPGamesRepository(DatabaseConnection):
    """XP gagnée dans les jeux, plafonnée par jour (réglage gameXpDailyCap, onglet XP du site)."""

    async def cap_game_xp(self, guild_id: int, user_id: int, amount: int, daily_cap: int) -> int:
        """Compte `amount` XP de jeu pour aujourd'hui sans dépasser `daily_cap` (0 : pas de plafond).
        Retourne l'XP à donner vraiment (0 si le plafond est atteint). L'XP elle-même est ajoutée par add_xp."""
        query = """
            INSERT INTO GameXp (GuildId, UserId, Day, Earned) VALUES ($1, $2, CURRENT_DATE, 0)
            ON CONFLICT (GuildId, UserId) DO UPDATE
                SET Day = CURRENT_DATE, Earned = CASE WHEN GameXp.Day = CURRENT_DATE THEN GameXp.Earned ELSE 0 END
            RETURNING Earned
        """
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                earned = await connection.fetchval(query, guild_id, user_id)
                gained = amount if daily_cap <= 0 else max(0, min(amount, daily_cap - earned))
                await connection.execute(
                    "UPDATE GameXp SET Earned = Earned + $3 WHERE GuildId = $1 AND UserId = $2",
                    guild_id, user_id, gained,
                )
                return gained
