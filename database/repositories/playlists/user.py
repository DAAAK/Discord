from database.connection import DatabaseConnection


class UserPlaylistRepository(DatabaseConnection):

    async def get_user_playlists(
        self,
        guild_id: int,
        user_id: int,
    ):
        pool = self._get_pool()

        query = """
            SELECT
                p.Id,
                p.Name,
                COUNT(pt.Id) AS TrackCount
            FROM Playlists p
            LEFT JOIN PlaylistTracks pt
                ON pt.PlaylistId = p.Id
            WHERE p.GuildId = $1
            AND p.UserId = $2
            GROUP BY p.Id, p.Name
            ORDER BY LOWER(p.Name)
        """

        async with pool.acquire() as connection:
            return await connection.fetch(query, guild_id, user_id)

    async def get_playlist(
        self,
        guild_id: int,
        user_id: int,
        name: str,
    ):
        pool = self._get_pool()

        query = """
            SELECT Id, Name
            FROM Playlists
            WHERE GuildId = $1
            AND UserId = $2
            AND LOWER(Name) = LOWER($3)
            LIMIT 1
        """

        async with pool.acquire() as connection:
            return await connection.fetchrow(query, guild_id, user_id, name)
