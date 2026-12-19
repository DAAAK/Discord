from discord.ext.commands import Bot

from .cog import WelcomeCog


async def setup(bot: Bot):
    await bot.add_cog(WelcomeCog(bot))
