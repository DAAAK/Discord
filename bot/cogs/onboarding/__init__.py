from discord.ext.commands import Bot

from .cog import OnboardingCog


async def setup(bot: Bot):
    await bot.add_cog(OnboardingCog(bot))
