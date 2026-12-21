import discord

from ..playlist_pick import PlaylistPicker, Song


class PlaylistButton:

    # =====================================================
    # AJOUTER À UNE PLAYLIST
    # =====================================================

    @discord.ui.button(
        label="Playlist",
        emoji="➕",
        style=discord.ButtonStyle.secondary,
        custom_id="music:playlist",
    )
    async def add_to_playlist(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        # Menu visible par lui seul : ses playlists, ou en créer une
        track = self.cog.get_state(self.guild_id).current

        if track is None or not track.webpage_url:
            await interaction.response.send_message("❌ Aucun son en cours à ajouter.", ephemeral=True)
            return

        song = Song(track.title, track.webpage_url, track.uploader, track.duration, track.thumbnail)
        db = self.cog.bot.database
        rows = await db.get_user_playlists(self.guild_id, interaction.user.id)

        await interaction.response.send_message(
            f"➕ **{track.title}**", view=PlaylistPicker(db, song, rows), ephemeral=True)
