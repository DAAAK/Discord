from discord.ext.commands import Bot

from .cog import PlaylistCog
from .youtube import YTDL_PLAYLIST_OPTIONS

__all__ = ["PlaylistCog", "YTDL_PLAYLIST_OPTIONS"]


async def setup(
    bot: Bot,
) -> None:

    await bot.add_cog(PlaylistCog(bot))
