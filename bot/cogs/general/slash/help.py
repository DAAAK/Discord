import discord
from discord import app_commands

from utils.checks import channel_only


class HelpCommandsMixin:

    # =====================================================
    # /HELP
    # =====================================================

    @app_commands.command(name="help", description="Actualise le menu des commandes.")
    @channel_only("help")
    async def help_command(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer(ephemeral=True)

        await self.refresh_help_message(interaction.guild_id, interaction.channel_id)

        await interaction.followup.send(
            "✅ La liste des commandes a été actualisée.", ephemeral=True
        )
