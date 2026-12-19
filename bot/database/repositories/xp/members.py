from database.connection import DatabaseConnection


class XPMembersRepository(DatabaseConnection):

    async def ensure_members(self, guild_id: int, members: list[tuple[int, str]]) -> None:
        """Ajoute les membres absents de UserXP (0 XP) et met à jour les pseudos, en une requête."""
        if not members:
            return

        query = """
            INSERT INTO UserXP (GuildId, UserId, UserName, XP, Level)
            SELECT $1, member.id, member.name, 0, 0
            FROM unnest($2::bigint[], $3::text[]) AS member(id, name)
            ON CONFLICT (GuildId, UserId) DO UPDATE SET UserName = EXCLUDED.UserName
        """

        ids = [member_id for member_id, _ in members]
        names = [name for _, name in members]

        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, ids, names)
