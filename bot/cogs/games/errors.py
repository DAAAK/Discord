import discord
from discord import app_commands

from utils.checks import WrongChannel


class GamesErrorHandler:

    # =====================================================
    # ERRORS
    # =====================================================

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:

        if isinstance(error, WrongChannel):

            message = (
                "❌ Cette commande peut uniquement "
                f"être utilisée dans <#{error.channel_id}>."
            )

        else:

            print("❌ Erreur Games : " f"{type(error).__name__}: {error}")

            message = (
                "❌ Une erreur est survenue pendant " "l'exécution de la commande."
            )

        try:

            if interaction.response.is_done():

                await interaction.followup.send(message, ephemeral=True)

            else:

                await interaction.response.send_message(message, ephemeral=True)

        except discord.NotFound:

            print("⚠️ Interaction Discord expirée.")
