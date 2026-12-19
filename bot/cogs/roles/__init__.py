from discord.ext import commands

from .cog import RolesCog


async def setup(bot: commands.Bot):
    await bot.add_cog(RolesCog(bot))
