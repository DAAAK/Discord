import discord
from discord import app_commands
from discord.ext import commands

from database import Database
from utils.checks import (
    WrongChannel,
    MissingPermission,
)

from .help_message import HelpMessageMixin
from .slash import HelpAdminCommandMixin, HelpCommandsMixin


class GeneralCog(HelpCommandsMixin, HelpAdminCommandMixin, HelpMessageMixin, commands.Cog):

    def __init__(self, bot: commands.Bot, database: Database):
        self.bot = bot
        self.database = database

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        # Les commandes du bot ont changé (nouvelle version) : on met à jour tous les menus d'aide.
        if not getattr(self.bot, "commands_changed", False):
            return

        self.bot.commands_changed = False

        for guild in self.bot.guilds:
            if await self.bot.guild_settings.channel_for(guild.id, "help") is None:
                continue
            if not await self.bot.guild_settings.is_enabled(guild.id, "help"):
                continue

            try:
                await self.refresh_help_message(guild.id)
            except discord.HTTPException as error:
                print(f"⚠️ Menu d'aide de {guild.name} non mis à jour : {error}")

    @commands.Cog.listener()
    async def on_guild_configured(self, guild: discord.Guild) -> None:
        # Après /setup : publie le menu d'aide dans le salon choisi.
        if await self.bot.guild_settings.is_enabled(guild.id, "help"):
            await self.refresh_help_message(guild.id)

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

        elif isinstance(error, MissingPermission):

            message = "❌ Tu n'as pas les permissions requises pour utiliser cette commande."

        else:

            print("❌ Erreur commande General : " f"{type(error).__name__}: {error}")

            message = (
                "❌ Une erreur est survenue pendant " "l'exécution de la commande."
            )

        if interaction.response.is_done():

            await interaction.followup.send(message, ephemeral=True)

        else:

            await interaction.response.send_message(message, ephemeral=True)
