import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import playlist_autocomplete


class PlaylistDeleteCommand:

    # =========================================================
    # DELETE PLAYLIST
    # =========================================================

    @app_commands.command(
        name="playlist-delete",
        description="Supprime une de tes playlists.",
    )
    @app_commands.describe(
        playlist="Playlist à supprimer",
    )
    @app_commands.autocomplete(playlist=playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_delete(
        self,
        interaction: discord.Interaction,
        playlist: str,
    ) -> None:

        if interaction.guild is None:
            return

        deleted = await self.db.delete_playlist(
            interaction.guild.id,
            interaction.user.id,
            playlist,
        )

        if not deleted:
            await interaction.response.send_message(
                "❌ Cette playlist n'existe pas " "ou ne t'appartient pas.",
                ephemeral=True,
            )

        await interaction.response.send_message(
            f"🗑️ Playlist **{playlist}** supprimée.",
            ephemeral=True,
        )
