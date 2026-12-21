import asyncio

import discord


class DJButton:

    # =====================================================
    # DJ MODE
    # =====================================================

    @discord.ui.button(
        label="DJ",
        emoji="🎧",
        style=discord.ButtonStyle.secondary,
        custom_id="music:dj",
    )
    async def dj(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        guild = interaction.guild

        if guild is None:
            return

        state = self.cog.get_state(self.guild_id)

        # ACTIVE / DESACTIVE
        state.dj_mode = not state.dj_mode

        if state.dj_mode:

            # Le morceau actuellement joué devient
            # immédiatement la référence du DJ.
            # (Un morceau choisi par le DJ ne remplace pas la référence : sinon il dérive.)
            if state.current is not None:
                if not state.current.is_dj_track or state.dj_seed is None:
                    state.dj_seed = state.current

                self.cog.add_to_dj_history(state, state.current.title)

            await interaction.response.defer()

            await self.cog.update_player_message(guild)

            # Commence immédiatement à préparer
            # la prochaine musique.
            if state.current is not None:
                state.dj_prefetched_track = None
                self.cog.start_dj_prefetch(guild)

            # Cas particulier :
            # aucune musique ne joue mais on possède
            # encore une seed.
            voice_client = guild.voice_client

            if (
                voice_client is not None
                and not voice_client.is_playing()
                and not voice_client.is_paused()
                and not state.queue
                and state.dj_seed is not None
            ):
                asyncio.create_task(self.cog.play_next(guild))

            return

        # DJ OFF (l'artiste verrouillé par « /play artiste: » est libéré)
        state.dj_generating = False
        state.dj_artist = None

        state.dj_prefetched_track = None

        if state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():
            state.dj_prefetch_task.cancel()

        state.dj_prefetch_task = None

        await interaction.response.defer()

        await self.cog.update_player_message(guild)
