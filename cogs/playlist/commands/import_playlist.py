import asyncio

import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import playlist_autocomplete


class PlaylistImportCommand:

    # =========================================================
    # IMPORT YOUTUBE PLAYLIST
    # =========================================================

    @app_commands.command(
        name="playlist-import",
        description=(
            "Importe une playlist YouTube entière " "dans une de tes playlists."
        ),
    )
    @app_commands.describe(
        playlist="Playlist Discord de destination",
        url="URL de la playlist YouTube",
    )
    @app_commands.autocomplete(playlist=playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_import(
        self,
        interaction: discord.Interaction,
        playlist: str,
        url: str,
    ) -> None:

        if interaction.guild is None:
            return

        # Vérifie l'URL
        url = url.strip()

        if not url.startswith(("http://", "https://")):
            await interaction.response.send_message(
                "❌ Tu dois fournir une URL YouTube valide.",
                ephemeral=True,
            )
            return

        # Vérifie la playlist Discord
        db_playlist = await self.db.get_playlist(
            interaction.guild.id,
            interaction.user.id,
            playlist,
        )

        if db_playlist is None:
            await interaction.response.send_message(
                f"❌ La playlist **{playlist}** " f"n'existe pas.",
                ephemeral=True,
            )
            return

        # L'extraction peut prendre plusieurs secondes.
        await interaction.response.defer(ephemeral=True, thinking=True)

        # Extraction YouTube
        try:
            (
                youtube_title,
                tracks,
            ) = await asyncio.to_thread(
                self.extract_youtube_playlist,
                url,
            )

        except Exception as error:
            print(f"❌ Import playlist YouTube : {error}")

            await interaction.followup.send(
                "❌ Impossible de récupérer " "cette playlist YouTube.",
                ephemeral=True,
            )
            return

        # Vérification
        if not tracks:
            await interaction.followup.send(
                "❌ Aucun morceau exploitable " "n'a été trouvé dans cette playlist.",
                ephemeral=True,
            )
            return

        await self.save_imported_tracks(
            interaction, db_playlist, youtube_title, tracks
        )
