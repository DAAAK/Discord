import asyncio
import random

from typing import Optional

import discord

from ..models import MusicTrack
from ..player.state import GuildMusicState
from .search import search_dj_candidates


class DJRecommendationMixin:

    # =========================================================
    # DJ MODE
    # =========================================================

    @staticmethod
    def add_to_dj_history(
        state: GuildMusicState,
        url: str,
    ) -> None:

        if not url:
            return
        state.dj_history.append(url)

        # On garde seulement les 50 derniers morceaux.
        state.dj_history = state.dj_history[-50:]

    search_dj_candidates = staticmethod(search_dj_candidates)

    async def get_dj_recommendation(
        self,
        guild: discord.Guild,
    ) -> Optional[MusicTrack]:

        state = self.get_state(guild.id)

        seed = state.dj_seed

        if seed is None:
            return None

        requester_id = (
            self.bot.user.id if self.bot.user is not None else seed.requester_id
        )

        try:
            candidates = await asyncio.to_thread(
                self.search_dj_candidates,
                seed,
                requester_id,
            )

        except Exception as error:
            print("❌ Recherche DJ impossible : " f"{error}")
            return None

        if not candidates:
            return None

        valid_candidates: list[MusicTrack] = []

        current_url = seed.webpage_url or seed.query

        for candidate in candidates:

            candidate_url = candidate.webpage_url or candidate.query

            # Ne rejoue pas immédiatement
            # le morceau servant de seed.
            if candidate_url == current_url:
                continue

            # Ne rejoue pas un morceau récemment joué.
            if candidate_url in state.dj_history:
                continue

            # Ne prend pas un morceau déjà
            # présent dans la queue.
            already_queued = any(
                (queued.webpage_url or queued.query) == candidate_url
                for queued in state.queue
            )
            if already_queued:
                continue

            valid_candidates.append(candidate)

        if not valid_candidates:
            return None

        # On reste parmi les résultats les plus pertinents,
        # mais avec un peu d'aléatoire.
        selection_pool = valid_candidates[:8]

        return random.choice(selection_pool)
