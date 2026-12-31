from database.connection import DatabaseConnection
from database.repositories.gacha import CLAIM_CARD


class GachaFusionRepository(DatabaseConnection):
    """Fusion : 5 persos différents d'une rareté (ils redeviennent libres) contre un perso libre de la
    rareté au-dessus."""

    async def gacha_fusion_cards(self, guild_id: int, user_id: int, rarity: str, count: int) -> list[dict]:
        """Les `count` persos de cette rareté proposés à la fusion (pas les verrouillés) : les moins populaires d'abord."""
        query = """
            SELECT CharacterId, Name, Anime, PopularityRank FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 AND Rarity = $3 AND NOT Locked ORDER BY PopularityRank DESC LIMIT $4
        """
        async with self._get_pool().acquire() as connection:
            return [dict(row) for row in await connection.fetch(query, guild_id, user_id, rarity, count)]

    async def fuse_gacha_cards(self, guild_id: int, user_id: int, rarity: str, character_ids: list[int],
                               card: dict) -> bool:
        """Retire ces persos et donne `card`, tout ou rien : False si l'un d'eux n'est plus au membre
        (échangé entre-temps) ou si `card` vient d'être pris par quelqu'un."""
        async with self._get_pool().acquire() as connection:
            try:
                async with connection.transaction():  # une exception annule tout
                    removed = await connection.fetch(
                        "DELETE FROM GachaCards WHERE GuildId = $1 AND UserId = $2 AND Rarity = $3 "
                        "AND CharacterId = ANY($4::int[]) AND NOT Locked RETURNING CharacterId",  # verrouillé entre-temps : annulé
                        guild_id, user_id, rarity, character_ids,
                    )
                    given = await connection.fetchval(
                        CLAIM_CARD, guild_id, user_id, card["id"], card["name"], card["anime"], card["image"],
                        card["rarity"], card["rank"],
                    ) if len(removed) == len(set(character_ids)) else None
                    if given is None:
                        raise _Cancel()
            except _Cancel:
                return False
        return True

    async def set_gacha_locks(self, guild_id: int, user_id: int, character_ids: list[int], locked: list[int]) -> None:
        """Parmi ces persos du membre, verrouille ceux de `locked` et déverrouille les autres."""
        query = """UPDATE GachaCards SET Locked = (CharacterId = ANY($4::int[]))
                   WHERE GuildId = $1 AND UserId = $2 AND CharacterId = ANY($3::int[])"""
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, user_id, character_ids, locked)

    async def gacha_locked_count(self, guild_id: int, user_id: int, rarity: str) -> int:
        query = "SELECT COUNT(*)::int FROM GachaCards WHERE GuildId = $1 AND UserId = $2 AND Rarity = $3 AND Locked"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, rarity)


class _Cancel(Exception):
    """Annule la fusion (la transaction est défaite)."""
