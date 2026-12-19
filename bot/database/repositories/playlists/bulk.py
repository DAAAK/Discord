from database.connection import DatabaseConnection


class PlaylistBulkTrackRepository(DatabaseConnection):

    async def add_playlist_tracks(
        self,
        playlist_id: int,
        tracks: list[dict],
    ) -> int:

        if not tracks:
            return 0

        pool = self._get_pool()

        async with pool.acquire() as connection:

            async with connection.transaction():

                start_position = await connection.fetchval(
                    """
                    SELECT COALESCE(MAX(Position), 0)
                    FROM PlaylistTracks
                    WHERE PlaylistId = $1
                    """,
                    playlist_id,
                )

                values = [
                    (
                        playlist_id,
                        track["title"],
                        track["url"],
                        track.get("uploader", "Inconnu"),
                        track.get("duration"),
                        track.get("thumbnail"),
                        start_position + index,
                    )
                    for index, track in enumerate(tracks, start=1)
                ]

                await connection.executemany(
                    """
                    INSERT INTO PlaylistTracks (
                        PlaylistId,
                        Title,
                        Url,
                        Uploader,
                        Duration,
                        Thumbnail,
                        Position
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """,
                    values,
                )

        return len(values)
