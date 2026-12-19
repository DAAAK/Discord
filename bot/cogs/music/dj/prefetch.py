import asyncio

from typing import Optional

import discord

from ..models import MusicTrack


class DJPrefetchMixin:

    async def prefetch_dj_track(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        # DJ désactivé.
        if not state.dj_mode:
            return

        # Il faut un morceau de référence.
        if state.dj_seed is None:
            return

        # Un morceau est déjà prêt.
        if state.dj_prefetched_track is not None:
            return

        print("🎧 DJ PREFETCH | Recherche basée sur : " f"{state.dj_seed.title}")

        try:
            track = await self.get_dj_recommendation(guild)

        except Exception as error:
            print("❌ DJ PREFETCH | " f"{error}")
            return

        # Le DJ a pu être désactivé
        # pendant la recherche.
        if not state.dj_mode:
            return

        if track is None:
            print("⚠️ DJ PREFETCH | " "Aucun morceau trouvé.")
            return

        state.dj_prefetched_track = track

        print("✅ DJ PREFETCH | Prêt : " f"{track.title}")

    def start_dj_prefetch(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        if not state.dj_mode:
            return

        if state.dj_seed is None:
            return

        if state.dj_prefetched_track is not None:
            return

        # Une recherche est déjà en cours.
        if state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():
            return

        state.dj_prefetch_task = asyncio.create_task(self.prefetch_dj_track(guild))

    async def generate_dj_track(
        self,
        guild: discord.Guild,
    ) -> Optional[MusicTrack]:

        state = self.get_state(guild.id)

        if not state.dj_mode:
            return None

        if state.dj_seed is None:
            return None

        if state.dj_generating:
            return None

        state.dj_generating = True

        try:
            track = await self.get_dj_recommendation(guild)
            return track

        finally:
            state.dj_generating = False
