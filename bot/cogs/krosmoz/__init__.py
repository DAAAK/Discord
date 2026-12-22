from discord.ext import commands

from .cog import KrosmozCog


async def setup(bot: commands.Bot):
    await bot.add_cog(KrosmozCog(bot))
