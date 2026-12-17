import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import playlist_autocomplete


class PlaylistRemoveCommand:

    # =========================================================
    # REMOVE TRACK
    # =========================================================

    @app_commands.command(
        name="playlist-remove",
        description="Retire une musique d'une playlist.",
    )
    @app_commands.describe(
        playlist="Nom de la playlist",
        position="Numéro de la musique",
    )
    @app_commands.autocomplete(playlist=playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_remove(
        self,
        interaction: discord.Interaction,
        playlist: str,
        position: int,
    ) -> None:

        if interaction.guild is None:
            return

        db_playlist = await self.db.get_playlist(
            interaction.guild.id,
            interaction.user.id,
            playlist,
        )

        if db_playlist is None:
            await interaction.response.send_message(
                "❌ Cette playlist n'existe pas.",
                ephemeral=True,
            )
            return

        removed = await self.db.remove_playlist_track(
            db_playlist["id"],
            position,
        )

        if not removed:
            await interaction.response.send_message(
                "❌ Aucune musique à cette position.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            "🗑️ Musique retirée de la playlist.",
            ephemeral=True,
        )
