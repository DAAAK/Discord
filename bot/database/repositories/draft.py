import json

from database.connection import DatabaseConnection


class DraftRepository(DatabaseConnection):
    """/draft : persos modifiés, retirés ou ajoutés par un serveur (le reste vient de shared/draft.json)."""

    async def draft_characters(self, guild_id: int) -> list[dict]:
        query = "SELECT CharacterId, Name, Anime, Image, Rarity, Stats, Removed FROM DraftCharacters WHERE GuildId = $1"
        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id)
        return [{"id": row["characterid"], "name": row["name"], "anime": row["anime"], "image": row["image"],
                 "rarity": row["rarity"], "stats": json.loads(row["stats"]) if isinstance(row["stats"], str) else dict(row["stats"]),
                 "removed": row["removed"]} for row in rows]

    async def save_draft_character(self, guild_id: int, character: dict, removed: bool = False) -> None:
        """Ajoute ou remplace un perso pour ce serveur (removed=True : le retire du jeu). Utilisé par les tests,
        le site écrit dans la même table."""
        query = """INSERT INTO DraftCharacters (GuildId, CharacterId, Name, Anime, Image, Stats, Removed, Rarity)
                   VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8)
                   ON CONFLICT (GuildId, CharacterId) DO UPDATE SET Name = $3, Anime = $4, Image = $5,
                   Stats = $6::jsonb, Removed = $7, Rarity = $8, UpdatedAt = NOW()"""
        async with self._get_pool().acquire() as connection:
            await connection.execute(query, guild_id, character["id"], character["name"], character.get("anime"),
                                     character.get("image"), json.dumps(character.get("stats", {})), removed,
                                     character.get("rarity"))
