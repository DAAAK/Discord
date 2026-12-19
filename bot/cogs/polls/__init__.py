from discord.ext import commands

from .cog import PollsCog


async def setup(bot: commands.Bot):
    await bot.add_cog(PollsCog(bot))
