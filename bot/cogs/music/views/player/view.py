from typing import TYPE_CHECKING

import discord

from .checks import VoiceCheckMixin
from .dj import DJButton
from .favorite import FavoriteButton
from .history import HistoryButton
from .lyrics import LyricsButton
from .leave import LeaveButton
from .playback import PlaybackButtons
from .queue import QueueButton
from .shuffle import ShuffleButton
from .stop import StopButton

if TYPE_CHECKING:
    from ...cog import MusicCog


# Les boutons sont collectés dans l'ordre inverse du MRO :
# les mixins sont donc listés du dernier bouton au premier.
class MusicPlayerView(
    VoiceCheckMixin,
    HistoryButton,
    FavoriteButton,
    LyricsButton,
    DJButton,
    ShuffleButton,
    LeaveButton,
    QueueButton,
    StopButton,
    PlaybackButtons,
    discord.ui.View,
):

    def __init__(
        self,
        cog: "MusicCog",
        guild_id: int,
    ):
        super().__init__(timeout=None)

        self.cog = cog
        self.guild_id = guild_id

        state = self.cog.get_state(guild_id)

        # =============================================
        # RANDOM
        # =============================================

        if not state.playlist_mode:
            self.remove_item(self.shuffle)

        elif state.shuffle_enabled:
            self.shuffle.style = discord.ButtonStyle.success
            self.shuffle.label = "Random ON"

        else:
            self.shuffle.style = discord.ButtonStyle.secondary
            self.shuffle.label = "Random"

        # =============================================
        # DJ
        # =============================================

        if state.dj_mode:
            self.dj.style = discord.ButtonStyle.success
            self.dj.label = f"DJ : {state.dj_artist['name']}"[:80] if state.dj_artist else "DJ ON"
        else:
            self.dj.style = discord.ButtonStyle.secondary
            self.dj.label = "DJ"
