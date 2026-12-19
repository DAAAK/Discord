from discord.ext import commands

from cogs.economy.cog import EconomyCog


async def setup(bot: commands.Bot):
    await bot.add_cog(EconomyCog(bot))
