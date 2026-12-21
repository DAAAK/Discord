import asyncio

from typing import Optional

import discord

from ..models import MusicTrack


# =========================================================
# ÉTAT DU LECTEUR
# =========================================================


class GuildMusicState:

    def __init__(self):
        self.queue: list[MusicTrack] = []
        self.current: Optional[MusicTrack] = None
        self.lock = asyncio.Lock()

        self.player_message: Optional[discord.Message] = None

        # Skip demandé (bouton / commande) : distingue un skip d'un flux coupé dans les logs
        self.skip_requested: bool = False
        self.text_channel_id: Optional[int] = None

        # Playlist
        self.playlist_mode: bool = False
        self.shuffle_enabled: bool = False

        # =============================================
        # DJ MODE
        # =============================================

        self.dj_mode: bool = False

        # Dernier morceau servant de référence au DJ.
        self.dj_seed: Optional[MusicTrack] = None

        # « /play artiste: » : artiste Deezer verrouillé, le DJ ne joue que lui (feats compris).
        self.dj_artist: Optional[dict] = None

        # URLs récemment jouées.
        self.dj_history: list[str] = []

        # Évite deux recherches DJ simultanées.
        self.dj_generating: bool = False

        # Morceau DJ déjà recherché pendant
        # que le morceau actuel joue.
        self.dj_prefetched_track: Optional[MusicTrack] = None

        # Tâche asyncio de recherche en arrière-plan.
        self.dj_prefetch_task: Optional[asyncio.Task] = None


def reset_state(state: GuildMusicState) -> None:
    """Vide la queue et désactive playlist / random / DJ."""

    state.queue.clear()
    state.current = None

    state.playlist_mode = False
    state.shuffle_enabled = False

    state.dj_mode = False
    state.dj_seed = None
    state.dj_artist = None
    state.dj_history.clear()
    state.dj_generating = False

    state.dj_prefetched_track = None

    if state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():
        state.dj_prefetch_task.cancel()

    state.dj_prefetch_task = None
