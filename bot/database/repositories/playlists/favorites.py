"""« Favoris du serveur » : la playlist remplie par le bouton ❤️ du lecteur (une par serveur).

C'est une playlist comme les autres (/playlist-show, /playlist-play), créée au premier ❤️ au nom du
bot. Si quelqu'un a déjà une playlist de ce nom, c'est elle qui sert.
"""
from database.connection import DatabaseConnection

FAVORITES = "Favoris du serveur"
_FIND = "SELECT Id FROM Playlists WHERE GuildId = $1 AND LOWER(Name) = LOWER($2)"


class FavoritesRepository(DatabaseConnection):

    async def toggle_favorite(self, guild_id: int, owner_id: int, title: str, url: str,
                              uploader: str | None, duration: int | None, thumbnail: str | None) -> bool:
        """Ajoute le morceau aux favoris, ou l'enlève s'il y est déjà : True si ajouté."""
        async with self._get_pool().acquire() as connection:
            async with connection.transaction():
                playlist_id = await connection.fetchval(_FIND, guild_id, FAVORITES)
                if playlist_id is None:
                    await connection.execute(
                        "INSERT INTO Playlists (GuildId, UserId, Name) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING",
                        guild_id, owner_id, FAVORITES)
                    playlist_id = await connection.fetchval(_FIND, guild_id, FAVORITES)

                position = await connection.fetchval(
                    "SELECT Position FROM PlaylistTracks WHERE PlaylistId = $1 AND Url = $2 LIMIT 1", playlist_id, url)
                if position is not None:
                    await connection.execute(
                        "DELETE FROM PlaylistTracks WHERE PlaylistId = $1 AND Position = $2", playlist_id, position)
                    await connection.execute(
                        "UPDATE PlaylistTracks SET Position = Position - 1 WHERE PlaylistId = $1 AND Position > $2",
                        playlist_id, position)
                    return False

                await connection.execute(
                    """INSERT INTO PlaylistTracks (PlaylistId, Title, Url, Uploader, Duration, Thumbnail, Position)
                       VALUES ($1, $2, $3, $4, $5, $6,
                               (SELECT COALESCE(MAX(Position), 0) + 1 FROM PlaylistTracks WHERE PlaylistId = $1))""",
                    playlist_id, title, url, uploader, duration, thumbnail)
                return True

    async def get_favorites(self, guild_id: int) -> list:
        """Les morceaux des favoris (vide si personne n'a encore cliqué ❤️)."""
        query = f"""SELECT t.Title, t.Url, t.Uploader, t.Duration, t.Thumbnail FROM PlaylistTracks t
                    WHERE t.PlaylistId = ({_FIND}) ORDER BY t.Position"""
        async with self._get_pool().acquire() as connection:
            return await connection.fetch(query, guild_id, FAVORITES)
