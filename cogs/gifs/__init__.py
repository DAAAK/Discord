from discord.ext import commands

from .cog import GifsCog


async def setup(bot: commands.Bot):
    await bot.add_cog(GifsCog(bot, bot.database))
