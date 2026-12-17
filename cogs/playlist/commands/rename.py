import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..autocomplete import playlist_autocomplete


class PlaylistRenameCommand:

    # =========================================================
    # RENAME PLAYLIST
    # =========================================================

    @app_commands.command(
        name="playlist-rename",
        description="Renomme une de tes playlists.",
    )
    @app_commands.describe(
        playlist="Playlist à renommer",
        nouveau_nom="Nouveau nom",
    )
    @app_commands.autocomplete(playlist=playlist_autocomplete)
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def playlist_rename(
        self,
        interaction: discord.Interaction,
        playlist: str,
        nouveau_nom: str,
    ) -> None:

        if interaction.guild is None:
            return

        nouveau_nom = nouveau_nom.strip()

        if not nouveau_nom:
            await interaction.response.send_message(
                "❌ Le nouveau nom est invalide.",
                ephemeral=True,
            )
            return

        if len(nouveau_nom) > 100:
            await interaction.response.send_message(
                "❌ Le nom ne peut pas dépasser 100 caractères.",
                ephemeral=True,
            )
            return

        existing = await self.db.get_playlist(
            interaction.guild.id,
            interaction.user.id,
            nouveau_nom,
        )

        if existing is not None:
            await interaction.response.send_message(
                f"❌ Tu as déjà une playlist nommée " f"**{nouveau_nom}**.",
                ephemeral=True,
            )
            return

        renamed = await self.db.rename_playlist(
            interaction.guild.id,
            interaction.user.id,
            playlist,
            nouveau_nom,
        )

        if not renamed:
            await interaction.response.send_message(
                "❌ Cette playlist n'existe pas " "ou ne t'appartient pas.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"✏️ **{playlist}** renommée en " f"**{nouveau_nom}**.",
            ephemeral=True,
        )
