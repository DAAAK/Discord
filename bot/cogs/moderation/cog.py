import discord
from discord import app_commands
from discord.ext import commands

from utils.checks import MissingPermission

from .slash import (
    BanCommandMixin,
    KickCommandMixin,
    PurgeCommandMixin,
    TimeoutCommandsMixin,
    WarnCommandsMixin,
)


class ModerationCog(
    TimeoutCommandsMixin,
    WarnCommandsMixin,
    PurgeCommandMixin,
    KickCommandMixin,
    BanCommandMixin,
    commands.Cog,
):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # =====================================================
    # ERRORS
    # =====================================================

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:

        if isinstance(error, MissingPermission):
            message = "❌ Tu n'as pas les permissions requises pour utiliser cette commande."

        else:
            print("❌ Erreur Moderation : " f"{type(error).__name__}: {error}")

            message = (
                "❌ Une erreur est survenue pendant " "l'exécution de la commande."
            )

        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
