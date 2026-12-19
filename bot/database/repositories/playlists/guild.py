from database.connection import DatabaseConnection


class GuildPlaylistRepository(DatabaseConnection):

    async def get_guild_playlist(
        self,
        guild_id: int,
        name: str,
    ):
        pool = self._get_pool()

        query = """
            SELECT
                Id,
                GuildId,
                UserId,
                Name
            FROM Playlists
            WHERE GuildId = $1
            AND LOWER(Name) = LOWER($2)
            LIMIT 1
        """

        async with pool.acquire() as connection:
            return await connection.fetchrow(query, guild_id, name)

    async def get_guild_playlists(
        self,
        guild_id: int,
    ):
        pool = self._get_pool()

        query = """
            SELECT
                p.Id,
                p.UserId,
                p.Name,
                COUNT(pt.Id) AS TrackCount
            FROM Playlists p
            LEFT JOIN PlaylistTracks pt
                ON pt.PlaylistId = p.Id
            WHERE p.GuildId = $1
            GROUP BY
                p.Id,
                p.UserId,
                p.Name
            ORDER BY LOWER(p.Name)
        """

        async with pool.acquire() as connection:
            return await connection.fetch(query, guild_id)
