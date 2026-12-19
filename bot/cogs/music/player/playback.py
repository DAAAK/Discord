import asyncio

import discord


class PlaybackMixin:

    # =========================================================
    # LECTURE DU PROCHAIN MORCEAU
    # =========================================================

    async def play_next(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        # =====================================================
        # Vérifications initiales
        # =====================================================

        voice_client = guild.voice_client

        if voice_client is None:
            state.current = None
            return

        if voice_client.is_playing() or voice_client.is_paused():
            return

        # =====================================================
        # QUEUE VIDE -> DJ
        # =====================================================

        if not state.queue:

            if not await self.fill_queue_from_dj(guild, state):
                return

        # =====================================================
        # Récupération du prochain morceau
        # =====================================================

        await self.start_next_track(guild, state)

    # =========================================================
    # FIN DU MORCEAU
    # =========================================================

    async def track_finished(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        state.current = None

        # Petit délai pour laisser Discord
        # terminer proprement l'ancienne source.
        await asyncio.sleep(0.1)

        await self.play_next(guild)

        await self.update_player_message(guild)
