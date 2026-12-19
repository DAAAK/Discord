from discord.ext import commands

from cogs.games.cog import GamesCog


async def setup(bot: commands.Bot):
    await bot.add_cog(GamesCog(bot))
