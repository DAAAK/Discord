from discord.ext import commands

from .cog import GeneralCog


async def setup(bot: commands.Bot):
    await bot.add_cog(GeneralCog(bot, bot.database))
