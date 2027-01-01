from datetime import datetime

from database.connection import DatabaseConnection


class GachaClaimsRepository(DatabaseConnection):
    """Gacha exclusif : à qui appartient un perso, persos déjà pris, délai entre deux claims."""

    async def gacha_owner(self, guild_id: int, character_id: int) -> int | None:
        query = "SELECT UserId FROM GachaCards WHERE GuildId = $1 AND CharacterId = $2"
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, character_id)

    async def taken_gacha_ranks(self, guild_id: int, first: int, last: int) -> set[int]:
        """Places au classement déjà prises sur ce serveur, entre `first` et `last` (tirer un perso libre)."""
        query = "SELECT PopularityRank FROM GachaCards WHERE GuildId = $1 AND PopularityRank BETWEEN $2 AND $3"
        async with self._get_pool().acquire() as connection:
            return {row["popularityrank"] for row in await connection.fetch(query, guild_id, first, last)}

    async def take_gacha_claim(self, guild_id: int, user_id: int, cooldown_minutes: int) -> datetime | None:
        """Réserve le claim du membre (une seule requête : pas de double claim en cliquant vite).
        None si c'est bon, sinon l'heure à laquelle il pourra claim de nouveau."""
        query = """
            INSERT INTO GachaClaims (GuildId, UserId, LastClaimAt) VALUES ($1, $2, NOW())
            ON CONFLICT (GuildId, UserId) DO UPDATE SET LastClaimAt = NOW()
            WHERE GachaClaims.LastClaimAt <= NOW() - make_interval(mins => $3)
            RETURNING LastClaimAt
        """
        async with self._get_pool().acquire() as connection:
            if await connection.fetchval(query, guild_id, user_id, cooldown_minutes) is not None:
                return None
            return await connection.fetchval(
                "SELECT LastClaimAt + make_interval(mins => $3) FROM GachaClaims WHERE GuildId = $1 AND UserId = $2",
                guild_id, user_id, cooldown_minutes,
            )

    async def release_gacha_claim(self, guild_id: int, user_id: int) -> None:
        """Rend le claim (le perso a été pris par quelqu'un d'autre juste avant)."""
        async with self._get_pool().acquire() as connection:
            await connection.execute(
                "UPDATE GachaClaims SET LastClaimAt = 'epoch' WHERE GuildId = $1 AND UserId = $2", guild_id, user_id
            )

    async def next_gacha_claim(self, guild_id: int, user_id: int, cooldown_minutes: int) -> datetime | None:
        """Quand le membre pourra claim de nouveau (sans rien réserver), ou None s'il peut déjà."""
        query = """
            SELECT LastClaimAt + make_interval(mins => $3) FROM GachaClaims
            WHERE GuildId = $1 AND UserId = $2 AND LastClaimAt + make_interval(mins => $3) > NOW()
        """
        async with self._get_pool().acquire() as connection:
            return await connection.fetchval(query, guild_id, user_id, cooldown_minutes)

    async def gacha_owners(self, guild_id: int, character_ids: list[int]) -> dict[int, int]:
        """{perso: propriétaire} pour ceux de la liste déjà pris sur ce serveur."""
        query = "SELECT CharacterId, UserId FROM GachaCards WHERE GuildId = $1 AND CharacterId = ANY($2::bigint[])"
        async with self._get_pool().acquire() as connection:
            return {row["characterid"]: row["userid"] for row in await connection.fetch(query, guild_id, character_ids)}


    async def reset_gacha_timers(self, guild_id: int, user_id: int | None = None) -> int:
        """Tirages /gacha et délai de claim rendus tout de suite, pour un membre (ou tout le serveur si user_id est
        None). Persos et lancers gratuits restent. Retourne le nombre de membres qui avaient un délai en cours."""
        where, values = ("GuildId = $1 AND UserId = $2", (guild_id, user_id)) if user_id else ("GuildId = $1", (guild_id,))
        users = set()
        async with self._get_pool().acquire() as connection, connection.transaction():
            for table in ("GachaRolls", "GachaClaims"):
                rows = await connection.fetch(f"DELETE FROM {table} WHERE {where} RETURNING UserId", *values)
                users |= {row["userid"] for row in rows}
        return len(users)
