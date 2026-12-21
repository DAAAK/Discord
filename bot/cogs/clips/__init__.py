from discord.ext import commands

from .cog import ClipsCog


async def setup(bot: commands.Bot):
    await bot.add_cog(ClipsCog(bot))
