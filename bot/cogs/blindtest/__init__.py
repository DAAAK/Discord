from discord.ext import commands

from cogs.blindtest.cog import BlindtestCog


async def setup(bot: commands.Bot):
    await bot.add_cog(BlindtestCog(bot))
