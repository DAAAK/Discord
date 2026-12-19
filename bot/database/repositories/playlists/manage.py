from database.connection import DatabaseConnection


class PlaylistManageRepository(DatabaseConnection):

    async def create_playlist(
        self,
        guild_id: int,
        user_id: int,
        name: str,
    ) -> bool:

        pool = self._get_pool()

        query = """
            INSERT INTO Playlists (
                GuildId,
                UserId,
                Name
            )
            VALUES ($1, $2, $3)
            ON CONFLICT (
                GuildId,
                LOWER(Name)
            )
            DO NOTHING
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, user_id, name)

        return result != "INSERT 0 0"

    async def delete_playlist(
        self,
        guild_id: int,
        user_id: int,
        name: str,
    ) -> bool:

        pool = self._get_pool()

        query = """
            DELETE FROM Playlists
            WHERE GuildId = $1
            AND UserId = $2
            AND LOWER(Name) = LOWER($3)
        """

        async with pool.acquire() as connection:
            result = await connection.execute(query, guild_id, user_id, name)

        return result != "DELETE 0"

    async def rename_playlist(
        self,
        guild_id: int,
        user_id: int,
        name: str,
        new_name: str,
    ) -> bool:

        pool = self._get_pool()

        query = """
            UPDATE Playlists
            SET Name = $4
            WHERE GuildId = $1
            AND UserId = $2
            AND LOWER(Name) = LOWER($3)
        """

        async with pool.acquire() as connection:
            result = await connection.execute(
                query, guild_id, user_id, name, new_name
            )

        return result != "UPDATE 0"
