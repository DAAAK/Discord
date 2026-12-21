import asyncio
import random

from typing import Optional

import discord

from ..models import MusicTrack
from ..player.state import GuildMusicState
from .deezer import DeezerUnavailable
from .matching import artist_in, guess_artist, same_song, song_key
from .picker import pick_dj_track
from .search import search_dj_candidates


class DJRecommendationMixin:

    # =========================================================
    # DJ MODE
    # =========================================================

    @staticmethod
    def add_to_dj_history(
        state: GuildMusicState,
        title: str,
    ) -> None:
        """Retient un morceau joué (par son titre « nettoyé ») pour que le DJ ne le repropose pas."""
        key = song_key(title or "")
        if not key:
            return
        state.dj_history.append(key)

        # On garde seulement les 50 derniers morceaux.
        state.dj_history = state.dj_history[-50:]

    search_dj_candidates = staticmethod(search_dj_candidates)

    async def get_dj_recommendation(
        self,
        guild: discord.Guild,
    ) -> Optional[MusicTrack]:
        """Un morceau de l'artiste de référence (ou un feat), sinon d'un artiste au style proche.
        La référence (dj_seed) est le dernier morceau demandé par quelqu'un : le DJ ne dérive pas."""

        state = self.get_state(guild.id)
        seed = state.dj_seed

        if seed is None:
            return None

        requester_id = self.bot.user.id if self.bot.user is not None else seed.requester_id
        avoid = state.dj_history + [song_key(queued.title) for queued in state.queue]

        try:
            return await pick_dj_track(seed, avoid, requester_id, artist=state.dj_artist)
        except DeezerUnavailable as error:
            print(f"⚠️ DJ | Deezer indisponible ({str(error)[:80]}) : recherche YouTube filtrée.")

        return await self.youtube_dj_recommendation(seed, avoid, requester_id)

    async def youtube_dj_recommendation(
        self,
        seed: MusicTrack,
        avoid: list[str],
        requester_id: int,
    ) -> Optional[MusicTrack]:
        """Secours sans Deezer : recherche YouTube, mais seulement les morceaux où l'artiste est cité."""
        artist = guess_artist(seed.title, seed.uploader)

        if not artist:
            return None

        try:
            candidates = await asyncio.to_thread(self.search_dj_candidates, seed, requester_id)
        except Exception as error:
            print("❌ Recherche DJ impossible : " f"{error}")
            return None

        avoid = avoid + [song_key(seed.title)]
        valid = [
            candidate for candidate in candidates
            if artist_in(artist, candidate.title, candidate.uploader)
            and not any(same_song(song_key(candidate.title), other) for other in avoid)
        ]

        return random.choice(valid) if valid else None
