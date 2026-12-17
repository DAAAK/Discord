import asyncio

import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import playlist_autocomplete


class PlaylistAddCommand:

    # =========================================================
    # ADD
    # =========================================================

    @app_commands.command(
        name="playlist-add",
        description="Ajoute une musique à une playlist.",
    )
    @app_commands.describe(
        playlist="Nom de la playlist",
        recherche="Nom de la musique ou URL YouTube",
    )
    @app_commands.autocomplete(playlist=playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_add(
        self,
        interaction: discord.Interaction,
        playlist: str,
        recherche: str,
    ) -> None:

        if interaction.guild is None:
            return

        music = self.get_music_cog()

        if music is None:
            await interaction.response.send_message(
                "❌ Le système de musique est indisponible.",
                ephemeral=True,
            )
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

        await interaction.response.defer(ephemeral=True)

        try:
            track = await asyncio.to_thread(
                music.search_track,
                recherche,
                interaction.user.id,
            )

        except Exception as error:
            print(f"❌ Playlist yt-dlp : {error}")

            await interaction.followup.send(
                "❌ Impossible de trouver cette musique.",
                ephemeral=True,
            )
            return

        if track.webpage_url is None:
            await interaction.followup.send(
                "❌ Impossible de récupérer l'URL de cette musique.",
                ephemeral=True,
            )
            return

        await self.db.add_playlist_track(
            db_playlist["id"],
            track.title,
            track.webpage_url,
            track.uploader,
            track.duration,
            track.thumbnail,
        )

        await interaction.followup.send(
            f"✅ **{track.title}** ajouté à " f"**{db_playlist['name']}**.",
            ephemeral=True,
        )
