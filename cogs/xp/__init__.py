from discord.ext import commands

from .cog import XPCog


async def setup(bot: commands.Bot):
    await bot.add_cog(XPCog(bot, bot.database))
