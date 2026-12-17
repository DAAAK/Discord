import discord
from discord import app_commands

import config

from utils.checks import (
    has_required_role,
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
    @has_required_role()
    @channel_only(config.COMMANDS_CHANNEL_ID)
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

        updated = await self.database.update_command(name, description)

        if not updated:
            await interaction.response.send_message(
                f"❌ La commande `/{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_help_message()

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
    @has_required_role()
    @channel_only(config.COMMANDS_CHANNEL_ID)
    async def delete_cmd(self, interaction: discord.Interaction, name: str) -> None:

        name = name.strip().lstrip("/")

        deleted = await self.database.delete_command(name)

        if not deleted:
            await interaction.response.send_message(
                f"❌ La commande `/{name}` n'existe pas.", ephemeral=True
            )
            return

        await self.refresh_help_message()

        await interaction.response.send_message(
            f"🗑️ `/{name}` a été supprimée du Help.", ephemeral=True
        )
