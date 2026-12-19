from database.connection import DatabaseConnection


class StreamerRepository(DatabaseConnection):

    async def get_all_streamers(self) -> list[tuple[int, int, str, int]]:
        """Tous les streamers de tous les serveurs : (guild_id, user_id, twitch, live)."""
        pool = self._get_pool()

        query = """
            SELECT GuildId, DiscordUserId, TwitchUsername, LastLiveStatus
            FROM Streamers
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query)

        return [
            (row["guildid"], row["discorduserid"], row["twitchusername"], row["lastlivestatus"])
            for row in rows
        ]

    async def get_guild_streamers(self, guild_id: int) -> list[tuple[int, str, int]]:
        pool = self._get_pool()

        query = """
            SELECT DiscordUserId, TwitchUsername, LastLiveStatus
            FROM Streamers
            WHERE GuildId = $1
        """

        async with pool.acquire() as connection:
            rows = await connection.fetch(query, guild_id)

        return [
            (row["discorduserid"], row["twitchusername"], row["lastlivestatus"])
            for row in rows
        ]

    async def update_live_status(self, guild_id: int, discord_user_id: int, is_live: bool) -> bool:
        pool = self._get_pool()

        query = """
            UPDATE Streamers
            SET LastLiveStatus = $3
            WHERE GuildId = $1 AND DiscordUserId = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, discord_user_id, 1 if is_live else 0)

        return result != "UPDATE 0"

    async def add_streamer(self, guild_id: int, discord_id: int, twitch_name: str) -> bool:
        pool = self._get_pool()

        query = """
            INSERT INTO Streamers (GuildId, DiscordUserId, TwitchUsername, LastLiveStatus)
            VALUES ($1, $2, $3, 0)
            ON CONFLICT (GuildId, DiscordUserId) DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, discord_id, twitch_name)

        return result != "INSERT 0 0"

    async def delete_streamer(self, guild_id: int, discord_id: int) -> bool:
        pool = self._get_pool()

        query = """
            DELETE FROM Streamers
            WHERE GuildId = $1 AND DiscordUserId = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, discord_id)

        return result != "DELETE 0"

    async def update_streamer(self, guild_id: int, discord_id: int, new_twitch_name: str) -> bool:
        pool = self._get_pool()

        query = """
            UPDATE Streamers
            SET TwitchUsername = $3
            WHERE GuildId = $1 AND DiscordUserId = $2
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, discord_id, new_twitch_name)

        return result != "UPDATE 0"
