import discord
from discord import app_commands

import config

from utils.checks import (
    has_required_role,
    channel_only,
)


class HelpCommandsMixin:

    # =====================================================
    # /HELP
    # =====================================================

    @app_commands.command(name="help", description="Actualise la liste des commandes.")
    @channel_only(config.COMMANDS_CHANNEL_ID)
    async def help_command(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer(ephemeral=True)

        await self.refresh_help_message()

        await interaction.followup.send(
            "✅ La liste des commandes a été actualisée.", ephemeral=True
        )

    # =====================================================
    # /ADD-CMD
    # =====================================================

    @app_commands.command(
        name="add-cmd", description="Ajoute une commande au menu Help."
    )
    @app_commands.describe(
        name="Nom de la commande", description="Description de la commande"
    )
    @has_required_role()
    @channel_only(config.COMMANDS_CHANNEL_ID)
    async def add_cmd(
        self, interaction: discord.Interaction, name: str, description: str
    ) -> None:

        name = name.strip().lstrip("/")
        description = description.strip()

        if not name:
            await interaction.response.send_message(
                "❌ Le nom ne peut pas être vide.", ephemeral=True
            )
            return

        if not description:
            await interaction.response.send_message(
                "❌ La description ne peut pas être vide.", ephemeral=True
            )
            return

        added = await self.database.add_command(name, description)

        if not added:
            await interaction.response.send_message(
                f"❌ La commande `/{name}` existe déjà.", ephemeral=True
            )
            return

        await self.refresh_help_message()

        await interaction.response.send_message(
            f"✅ `/{name}` a été ajoutée au Help.", ephemeral=True
        )
