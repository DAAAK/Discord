from discord.ext.commands import Bot

from .cog import StatsCog


async def setup(bot: Bot):
    await bot.add_cog(StatsCog(bot))
