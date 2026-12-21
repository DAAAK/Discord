from discord.ext import commands

from .commands.controls import ControlCommands
from .commands.errors import MusicErrorHandler
from .commands.favorites import FavoritesPlayMixin
from .commands.leave import LeaveCommand
from .commands.play import PlayCommand
from .commands.queue import QueueCommand
from .commands.radio import RadioMixin
from .commands.stop import StopCommand
from .commands.voice import PlayVoiceMixin
from .dj.prefetch import DJPrefetchMixin
from .dj.recommendation import DJRecommendationMixin
from .embeds.player import PlayerEmbedMixin
from .embeds.track import TrackEmbedMixin
from .formatting import format_duration
from .player.after import AfterPlayingMixin
from .player.dj_queue import DJQueueMixin
from .player.history import HistoryRecordMixin
from .player.home import PlayerHomeMixin
from .player.message import PlayerMessageMixin
from .player.playback import PlaybackMixin
from .player.start import TrackStartMixin
from .player.state import GuildMusicState
from .ytdl import search_track


# =========================================================
# MUSIC COG
# =========================================================


# Les commandes sont collectées dans l'ordre inverse du MRO :
# les mixins de commandes sont listés de la dernière à la première.
class MusicCog(
    MusicErrorHandler,
    LeaveCommand,
    QueueCommand,
    StopCommand,
    ControlCommands,
    PlayCommand,
    RadioMixin,
    FavoritesPlayMixin,
    PlayVoiceMixin,
    PlaybackMixin,
    DJQueueMixin,
    TrackStartMixin,
    AfterPlayingMixin,
    PlayerMessageMixin,
    PlayerHomeMixin,
    HistoryRecordMixin,
    PlayerEmbedMixin,
    TrackEmbedMixin,
    DJPrefetchMixin,
    DJRecommendationMixin,
    commands.Cog,
):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

        # Une queue indépendante par serveur Discord
        self.states: dict[int, GuildMusicState] = {}

    # =========================================================
    # STATE
    # =========================================================

    def get_state(
        self,
        guild_id: int,
    ) -> GuildMusicState:

        if guild_id not in self.states:
            self.states[guild_id] = GuildMusicState()

        return self.states[guild_id]

    format_duration = staticmethod(format_duration)
    search_track = staticmethod(search_track)
