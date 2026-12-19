import discord

from .state import GuildMusicState


class DJQueueMixin:

    async def fill_queue_from_dj(
        self,
        guild: discord.Guild,
        state: GuildMusicState,
    ) -> bool:
        """Remplit la queue vide via le DJ. False = play_next doit s'arrêter."""

        if not (state.dj_mode and state.dj_seed is not None):

            state.current = None

            await self.update_player_message(guild)

            return False

        # ==========================================
        # PREFETCH DISPONIBLE
        # ==========================================

        if state.dj_prefetched_track is not None:

            dj_track = state.dj_prefetched_track

            # On consomme le morceau préchargé.
            state.dj_prefetched_track = None

            print("⚡ DJ PREFETCH | Utilisation : " f"{dj_track.title}")

            state.queue.append(dj_track)

        # ==========================================
        # PREFETCH ENCORE EN COURS
        # ==========================================

        elif state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():

            print("⏳ DJ | Attente du prefetch...")

            try:
                await state.dj_prefetch_task

            except Exception as error:
                print("❌ DJ PREFETCH TASK : " f"{error}")

            if state.dj_prefetched_track is not None:

                dj_track = state.dj_prefetched_track

                state.dj_prefetched_track = None

                print("⚡ DJ PREFETCH | Utilisation : " f"{dj_track.title}")

                state.queue.append(dj_track)

        # ==========================================
        # PAS DE PREFETCH
        # ==========================================

        if not state.queue:

            print("🎧 DJ | Aucun prefetch, " "recherche immédiate...")

            dj_track = await self.generate_dj_track(guild)

            if not state.dj_mode:

                state.current = None

                await self.update_player_message(guild)

                return False

            if dj_track is None:

                print("⚠️ DJ | Aucune recommandation " "trouvée.")

                state.current = None

                await self.update_player_message(guild)

                return False

            state.queue.append(dj_track)

        return True
