from discord.ext import commands

from cogs.gacha.cog import GachaCog


async def setup(bot: commands.Bot):
    await bot.add_cog(GachaCog(bot))
