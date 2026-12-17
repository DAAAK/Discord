import discord

from discord import app_commands

from utils.checks import WrongChannel


class MusicErrorHandler:

    async def cog_app_command_error(
        self,
        interaction: discord.Interaction,
        error: app_commands.AppCommandError,
    ) -> None:

        if isinstance(error, WrongChannel):

            message = (
                f"❌ Les commandes musique sont uniquement "
                f"disponibles dans <#{error.channel_id}>."
            )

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

            return

        print(f"❌ Erreur commande musique : {error}")
