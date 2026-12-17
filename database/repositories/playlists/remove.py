from database.connection import DatabaseConnection


class PlaylistTrackRemoveRepository(DatabaseConnection):

    async def remove_playlist_track(
        self,
        playlist_id: int,
        position: int,
    ) -> bool:

        pool = self._get_pool()

        async with pool.acquire() as connection:
            async with connection.transaction():

                deleted = await connection.fetchrow(
                    """
                    DELETE FROM PlaylistTracks
                    WHERE PlaylistId = $1
                    AND Position = $2
                    RETURNING Id
                    """,
                    playlist_id,
                    position,
                )

                if deleted is None:
                    return False

                await connection.execute(
                    """
                    UPDATE PlaylistTracks
                    SET Position = Position - 1
                    WHERE PlaylistId = $1
                    AND Position > $2
                    """,
                    playlist_id,
                    position,
                )

        return True
