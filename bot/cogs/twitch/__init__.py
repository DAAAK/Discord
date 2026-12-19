from discord.ext.commands import Bot

from cogs.twitch.cog import TwitchCog

__all__ = ["TwitchCog", "setup"]


async def setup(
    bot: Bot,
) -> None:

    await bot.add_cog(
        TwitchCog(
            bot,
            bot.database,
            bot.twitch_service,
        )
    )
