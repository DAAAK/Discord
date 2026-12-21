"""Bouton ➕ du lecteur : ranger le son en cours dans une de ses playlists, ou dans une nouvelle.

Le son est noté au moment du clic (il peut changer pendant que le membre choisit). Tout est
visible par lui seul ; les playlists sont les mêmes que /playlist-create, /playlist-play…
"""
from dataclasses import dataclass

import discord

NEW = "__new__"
MAX_SHOWN = 24  # un menu Discord : 25 choix, dont « Nouvelle playlist »


@dataclass
class Song:
    title: str
    url: str
    uploader: str | None
    duration: int | None
    thumbnail: str | None


def playlist_options(rows) -> list[discord.SelectOption]:
    options = [discord.SelectOption(label=row["name"][:100], value=str(row["id"]),
                                    description=f"{row['trackcount']} son(s)") for row in rows[:MAX_SHOWN]]
    return options + [discord.SelectOption(label="Nouvelle playlist…", value=NEW, emoji="➕")]


async def add_song(db, playlist_id: int, name: str, song: Song) -> str:
    """Le message pour le membre ; pas de doublon dans une même playlist."""
    if any(track["url"] == song.url for track in await db.get_playlist_tracks(playlist_id)):
        return f"ℹ️ **{song.title}** est déjà dans **{name}**."
    await db.add_playlist_track(playlist_id, song.title, song.url, song.uploader, song.duration, song.thumbnail)
    return f"✅ **{song.title}** ajouté à **{name}**."


class NewPlaylistModal(discord.ui.Modal, title="Nouvelle playlist"):
    name = discord.ui.TextInput(label="Nom de la playlist", max_length=100)

    def __init__(self, db, song: Song):
        super().__init__()
        self.db, self.song = db, song

    async def on_submit(self, interaction: discord.Interaction) -> None:
        name = self.name.value.strip()
        if not name or not await self.db.create_playlist(interaction.guild.id, interaction.user.id, name):
            await interaction.response.edit_message(
                content=f"❌ Une playlist « {name} » existe déjà sur le serveur : choisis un autre nom.")
            return
        playlist = await self.db.get_playlist(interaction.guild.id, interaction.user.id, name)
        text = await add_song(self.db, playlist["id"], playlist["name"], self.song)
        await interaction.response.edit_message(content=f"🎶 Playlist **{name}** créée.\n{text}", view=None)


class PlaylistPicker(discord.ui.View):
    def __init__(self, db, song: Song, rows):
        super().__init__(timeout=180)
        self.db, self.song = db, song
        self.names = {str(row["id"]): row["name"] for row in rows}
        self.choose.options = playlist_options(rows)

    @discord.ui.select(placeholder="Ajouter à quelle playlist ?")
    async def choose(self, interaction: discord.Interaction, select: discord.ui.Select) -> None:
        value = select.values[0]
        if value == NEW:
            await interaction.response.send_modal(NewPlaylistModal(self.db, self.song))
            return
        text = await add_song(self.db, int(value), self.names[value], self.song)
        await interaction.response.edit_message(content=text, view=None)
