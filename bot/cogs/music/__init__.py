from discord.ext.commands import Bot

from .cog import MusicCog
from .constants import FFMPEG_OPTIONS, YTDL_OPTIONS
from .models import MusicTrack
from .player.state import GuildMusicState
from .views.player import MusicPlayerView

__all__ = [
    "FFMPEG_OPTIONS",
    "YTDL_OPTIONS",
    "GuildMusicState",
    "MusicCog",
    "MusicPlayerView",
    "MusicTrack",
]


# =========================================================
# SETUP
# =========================================================


async def setup(bot: Bot) -> None:
    await bot.add_cog(MusicCog(bot))
