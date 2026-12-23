from discord.ext import commands

from .cog import QuestsCog


async def setup(bot: commands.Bot):
    await bot.add_cog(QuestsCog(bot))
