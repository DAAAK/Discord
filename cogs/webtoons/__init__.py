from discord.ext.commands import Bot

from cogs.webtoons.cog import WebtoonsCog
from cogs.webtoons.views import WebtoonView

__all__ = ["WebtoonView", "WebtoonsCog", "setup"]


async def setup(bot: Bot):
    await bot.add_cog(WebtoonsCog(bot, bot.database))
