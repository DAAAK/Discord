import math

from database.connection import DatabaseConnection

UPSERT_USER_XP = """
    INSERT INTO UserXP (
        GuildId,
        UserId,
        UserName,
        XP,
        Level
    )
    VALUES ($1, $2, $3, $4, $5)

    ON CONFLICT (GuildId, UserId)
    DO UPDATE SET
        XP = EXCLUDED.XP,
        UserName = EXCLUDED.UserName,
        Level = EXCLUDED.Level
"""


def compute_level(xp: int) -> int:
    # Exactement la même formule que ton bot C#
    return math.floor(math.sqrt(xp / 10.0))


class XPWriteRepository(DatabaseConnection):

    async def add_xp(
        self, guild_id: int, user_id: int, username: str, xp_to_add: int = 1
    ) -> tuple[bool, int, int]:

        pool = self._get_pool()

        try:
            async with pool.acquire() as connection:

                async with connection.transaction():

                    row = await connection.fetchrow(
                        """
                        SELECT XP, Level
                        FROM UserXP
                        WHERE GuildId = $1 AND UserId = $2
                        FOR UPDATE
                        """,
                        guild_id,
                        user_id,
                    )

                    if row is None:
                        current_xp = 0
                        current_level = 0
                    else:
                        current_xp = row["xp"]
                        current_level = row["level"]

                    new_xp = current_xp + xp_to_add
                    new_level = compute_level(new_xp)

                    leveled_up = new_level > current_level

                    await connection.execute(
                        UPSERT_USER_XP, guild_id, user_id, username, new_xp, new_level
                    )

            return (leveled_up, new_level, new_xp)

        except Exception as error:
            print(f"❌ DB error for {username}: {error}")

            return False, 0, 0

    async def set_user_xp(
        self, guild_id: int, user_id: int, username: str, xp: int
    ) -> tuple[int, int]:

        pool = self._get_pool()

        xp = max(0, xp)

        new_level = compute_level(xp)

        async with pool.acquire() as connection:
            await connection.execute(UPSERT_USER_XP, guild_id, user_id, username, xp, new_level)

        return xp, new_level
