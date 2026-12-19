import discord

from ...player.state import reset_state


class StopButton:

    # =====================================================
    # STOP
    # =====================================================

    @discord.ui.button(
        label="Stop",
        emoji="⏹️",
        style=discord.ButtonStyle.danger,
        custom_id="music:stop",
    )
    async def stop(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        # Acquitte silencieusement le clic
        await interaction.response.defer()

        guild = interaction.guild

        if guild is None:
            return

        state = self.cog.get_state(self.guild_id)

        # Important : vider la queue AVANT stop()
        # pour empêcher le lancement du suivant.
        reset_state(state)

        voice_client = guild.voice_client

        if voice_client is not None:

            if voice_client.is_playing() or voice_client.is_paused():
                voice_client.stop()

        # Actualise uniquement l'embed principal
        await self.cog.update_player_message(guild)
