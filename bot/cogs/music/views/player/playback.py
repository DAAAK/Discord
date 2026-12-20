import discord


class PlaybackButtons:

    # =====================================================
    # PAUSE / RESUME
    # =====================================================

    @discord.ui.button(
        label="Pause",
        emoji="⏸️",
        style=discord.ButtonStyle.secondary,
        custom_id="music:pause_resume",
    )
    async def pause_resume(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        guild = interaction.guild

        if guild is None:
            return

        voice_client = guild.voice_client

        if voice_client is None:
            await interaction.response.send_message(
                "❌ Je ne suis pas connecté au vocal.",
                ephemeral=True,
            )
            return

        if voice_client.is_paused():
            voice_client.resume()
            button.label = "Pause"
            button.emoji = "⏸️"
            await interaction.response.edit_message(view=self)
            return

        if voice_client.is_playing():
            voice_client.pause()
            button.label = "Reprendre"
            button.emoji = "▶️"
            await interaction.response.edit_message(view=self)
            return

        await interaction.response.send_message(
            "❌ Aucune musique en cours.",
            ephemeral=True,
        )

    # =====================================================
    # SKIP
    # =====================================================

    @discord.ui.button(
        label="Skip",
        emoji="⏭️",
        style=discord.ButtonStyle.primary,
        custom_id="music:skip",
    )
    async def skip(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        # Acquitte silencieusement le clic
        await interaction.response.defer()

        guild = interaction.guild

        if guild is None:
            return

        voice_client = guild.voice_client

        if voice_client is None:
            return

        if not voice_client.is_playing() and not voice_client.is_paused():
            return

        # Déclenche after_playing()
        # qui lancera automatiquement le suivant.
        self.cog.get_state(guild.id).skip_requested = True
        voice_client.stop()
