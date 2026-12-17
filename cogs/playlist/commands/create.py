import discord

from discord import app_commands

import config
from utils.checks import channel_only


class PlaylistCreateCommand:

    # =========================================================
    # CREATE
    # =========================================================

    @app_commands.command(
        name="playlist-create",
        description="Crée une nouvelle playlist.",
    )
    @app_commands.describe(
        nom="Nom de la playlist",
    )
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_create(
        self,
        interaction: discord.Interaction,
        nom: str,
    ) -> None:

        if interaction.guild is None:
            return

        nom = nom.strip()

        if not nom:
            await interaction.response.send_message(
                "❌ Le nom de la playlist est invalide.",
                ephemeral=True,
            )
            return

        if len(nom) > 100:
            await interaction.response.send_message(
                "❌ Le nom ne peut pas dépasser 100 caractères.",
                ephemeral=True,
            )
            return

        created = await self.db.create_playlist(
            interaction.guild.id,
            interaction.user.id,
            nom,
        )

        if not created:
            await interaction.response.send_message(
                f"❌ Tu as déjà une playlist nommée **{nom}**.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"✅ Playlist **{nom}** créée.",
            ephemeral=True,
        )
