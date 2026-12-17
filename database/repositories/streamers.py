from database.connection import DatabaseConnection


class StreamerRepository(DatabaseConnection):

    async def get_all_streamers(self) -> list[tuple[int, str, int]]:

        pool = self._get_pool()

        query = """
            SELECT
                DiscordUserId,
                TwitchUsername,
                LastLiveStatus
            FROM Streamers
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [
            (row["discorduserid"], row["twitchusername"], row["lastlivestatus"])
            for row in rows
        ]

    async def update_live_status(self, discord_user_id: int, is_live: bool) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Streamers
            SET LastLiveStatus = $2
            WHERE DiscordUserId = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(
                query, discord_user_id, 1 if is_live else 0
            )

        return result != "UPDATE 0"

    async def add_streamer(self, discord_id: int, twitch_name: str) -> bool:

        pool = self._get_pool()

        query = """
            INSERT INTO Streamers (
                DiscordUserId,
                TwitchUsername,
                LastLiveStatus
            )
            VALUES ($1, $2, 0)

            ON CONFLICT (DiscordUserId)
            DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, discord_id, twitch_name)

        return result != "INSERT 0 0"

    async def delete_streamer(self, discord_id: int) -> bool:

        pool = self._get_pool()

        query = """
            DELETE FROM Streamers
            WHERE DiscordUserId = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, discord_id)

        return result != "DELETE 0"

    async def update_streamer(self, discord_id: int, new_twitch_name: str) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Streamers
            SET TwitchUsername = $2
            WHERE DiscordUserId = $1
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, discord_id, new_twitch_name)

        return result != "UPDATE 0"
