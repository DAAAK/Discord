from database.connection import DatabaseConnection


class PlaylistTrackRepository(DatabaseConnection):

    async def get_playlist_tracks(
        self,
        playlist_id: int,
    ):
        pool = self._get_pool()

        query = """
            SELECT
                Id,
                Title,
                Url,
                Uploader,
                Duration,
                Thumbnail,
                Position
            FROM PlaylistTracks
            WHERE PlaylistId = $1
            ORDER BY Position
        """

        async with pool.acquire() as connection:
            return await connection.fetch(query, playlist_id)

    async def add_playlist_track(
        self,
        playlist_id: int,
        title: str,
        url: str,
        uploader: str,
        duration: int | None,
        thumbnail: str | None,
    ) -> None:

        pool = self._get_pool()

        query = """
            INSERT INTO PlaylistTracks (
                PlaylistId,
                Title,
                Url,
                Uploader,
                Duration,
                Thumbnail,
                Position
            )
            VALUES (
                $1, $2, $3, $4, $5, $6,
                (
                    SELECT COALESCE(MAX(Position), 0) + 1
                    FROM PlaylistTracks
                    WHERE PlaylistId = $1
                )
            )
        """

        async with pool.acquire() as connection:
            await connection.execute(
                query, playlist_id, title, url, uploader, duration, thumbnail
            )
