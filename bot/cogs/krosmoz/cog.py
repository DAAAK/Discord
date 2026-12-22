"""Module Krosmoz (univers Dofus / Wakfu) : /dieu et Rubilax. Devine le sort et le quiz perso Krosmoz
sont dans le module Jeux (cogs/games)."""
import time

import discord
from discord.ext import commands

from cogs.blindtest.answers import normalize
from services.rubilax import called_line

from .gods import GodsCommand

RUBILAX_COOLDOWN = 20  # secondes entre deux réponses de Rubilax dans un même salon


class KrosmozCog(GodsCommand, commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.rubilax_last: dict[int, float] = {}

    @commands.Cog.listener("on_message")
    async def _rubilax(self, message: discord.Message) -> None:
        """Quelqu'un écrit « Rubilax » : le Shushu répond (une fois toutes les 20 s par salon)."""
        if message.guild is None or message.author.bot or "rubilax" not in normalize(message.content):
            return
        guild_id = message.guild.id
        if not await self.bot.guild_settings.is_enabled(guild_id, "krosmoz"):
            return
        if not (await self.bot.guild_settings.options(guild_id, "krosmoz")).get("rubilax"):
            return
        now = time.monotonic()
        if now - self.rubilax_last.get(message.channel.id, 0) < RUBILAX_COOLDOWN:
            return
        self.rubilax_last[message.channel.id] = now
        language = await self.bot.guild_settings.language(guild_id)
        try:
            await message.reply(called_line(language), mention_author=False)
        except discord.HTTPException:
            pass
