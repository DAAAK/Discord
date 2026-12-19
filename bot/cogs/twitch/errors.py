import discord

from discord import app_commands

from utils.checks import MissingPermission


class TwitchErrorsMixin:

    # =====================================================
    # ERRORS
    # =====================================================

    async def cog_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:

        if isinstance(
            error,
            MissingPermission,
        ):

            message = "❌ Tu n'as pas les permissions requises pour utiliser cette commande."

        else:

            print("❌ Erreur Twitch command : " f"{type(error).__name__}: {error}")

            message = (
                "❌ Une erreur est survenue pendant " "l'exécution de la commande."
            )

        try:

            if interaction.response.is_done():

                await interaction.followup.send(
                    message,
                    ephemeral=True,
                )

            else:

                await interaction.response.send_message(
                    message,
                    ephemeral=True,
                )

        except discord.NotFound:

            print("⚠️ Interaction Twitch expirée.")
