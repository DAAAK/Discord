from database.connection import DatabaseConnection
from database.repositories.gacha import ADD_CARD


class GachaFusionRepository(DatabaseConnection):
    """Fusion : des doublons d'une rareté sont échangés contre un perso de la rareté au-dessus."""

    async def count_gacha_duplicates(self, guild_id: int, user_id: int, rarity: str) -> int:
        """Exemplaires en trop (au-delà du premier de chaque perso) de cette rareté."""
        query = """
            SELECT COALESCE(SUM(Copies - 1), 0)::int FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 AND Rarity = $3 AND Copies > 1
        """

        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, rarity)

    async def fuse_gacha_duplicates(self, guild_id: int, user_id: int, rarity: str, count: int,
                                    card: dict) -> int | None:
        """Retire `count` doublons de `rarity` et ajoute `card`, tout ou rien. Les persos qui ont le plus
        de doublons partent en premier ; chaque perso garde au moins un exemplaire. Retourne le nombre
        d'exemplaires du nouveau perso, ou None s'il n'y a plus assez de doublons."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                rows = await connection.fetch(
                    """SELECT CharacterId, Copies FROM GachaCards
                       WHERE GuildId = $1 AND UserId = $2 AND Rarity = $3 AND Copies > 1
                       ORDER BY Copies DESC, PopularityRank DESC FOR UPDATE""",
                    guild_id, user_id, rarity,
                )

                if sum(row["copies"] - 1 for row in rows) < count:
                    return None

                remaining = count
                for row in rows:
                    taken = min(row["copies"] - 1, remaining)
                    await connection.execute(
                        "UPDATE GachaCards SET Copies = Copies - $4 WHERE GuildId = $1 AND UserId = $2 AND CharacterId = $3",
                        guild_id, user_id, row["characterid"], taken,
                    )
                    remaining -= taken
                    if remaining == 0:
                        break

                return await connection.fetchval(
                    ADD_CARD, guild_id, user_id, card["id"], card["name"], card["anime"], card["image"],
                    card["rarity"], card["rank"],
                )
