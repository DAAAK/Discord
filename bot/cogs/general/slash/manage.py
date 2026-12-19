import discord
from discord import app_commands

from utils.checks import (
    requires_permissions,
    channel_only,
)

from ..help_message import HelpMessageMixin


class ManageCommandsMixin:

    # =====================================================
    # /UPDATE-CMD
    # =====================================================

    @app_commands.command(
        name="update-cmd", description="Modifie une commande du menu Help."
    )
    @app_commands.describe(
        name="Commande à modifier", description="Nouvelle description"
    )
    @app_commands.autocomplete(name=HelpMessageMixin.command_autocomplete)
    @requires_permissions(manage_guild=True)
    @channel_only("help")
    async def update_cmd(
        self, interaction: discord.Interaction, name: str, description: str
    ) -> None:

        name = name.strip().lstrip("/")
        description = description.strip()

        if not description:
            await interaction.response.send_message(
                "❌ La description ne peut pas être vide.", ephemeral=True
            )
            return

        updated = await self.database.update_command(interaction.guild_id, name, description)

        if not updated:
            await interaction.response.send_message(
                f"❌ La commande `/{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_help_message(interaction.guild_id, interaction.channel_id)

        await interaction.response.send_message(
            f"✅ `/{name}` a été mise à jour.", ephemeral=True
        )

    # =====================================================
    # /DELETE-CMD
    # =====================================================

    @app_commands.command(
        name="delete-cmd", description="Supprime une commande du menu Help."
    )
    @app_commands.describe(name="Commande à supprimer")
    @app_commands.autocomplete(name=HelpMessageMixin.command_autocomplete)
    @requires_permissions(manage_guild=True)
    @channel_only("help")
    async def delete_cmd(self, interaction: discord.Interaction, name: str) -> None:

        name = name.strip().lstrip("/")

        deleted = await self.database.delete_command(interaction.guild_id, name)

        if not deleted:
            await interaction.response.send_message(
                f"❌ La commande `/{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_help_message(interaction.guild_id, interaction.channel_id)

        await interaction.response.send_message(
            f"🗑️ `/{name}` a été supprimée du Help.", ephemeral=True
        )
