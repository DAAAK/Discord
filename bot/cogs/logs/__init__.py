from discord.ext.commands import Bot

from .cog import LogsCog


async def setup(bot: Bot):
    await bot.add_cog(LogsCog(bot))
