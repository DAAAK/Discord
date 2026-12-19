import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from services.i18n import t

from .start import StartBlindtestCommand


class BlindtestCog(StartBlindtestCommand, commands.Cog):
    """Blind test en vocal (module Jeux)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Partie en cours par serveur : (tâche, ID de celui qui l'a lancée).
        # Partagé avec la musique, qui attend la fin de la partie.
        self.games: dict[int, tuple[asyncio.Task, int]] = {}
        bot.blindtests = self.games

    @app_commands.command(name="blindtest-stop", description="Arrête le blind test en cours.")
    async def blindtest_stop(self, interaction: discord.Interaction) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        game = self.games.get(interaction.guild_id)

        if game is None:
            await interaction.response.send_message(t(language, "blindtest.not_running"), ephemeral=True)
            return

        task, starter_id = game
        moderator = isinstance(interaction.user, discord.Member) and interaction.user.guild_permissions.manage_messages

        if interaction.user.id != starter_id and not moderator:
            await interaction.response.send_message(t(language, "blindtest.not_allowed"), ephemeral=True)
            return

        task.cancel()  # la partie affiche quand même les scores et quitte le vocal
        await interaction.response.send_message(t(language, "blindtest.stopped"))
