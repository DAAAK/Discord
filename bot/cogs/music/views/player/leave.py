import discord

from ...player.state import reset_state


class LeaveButton:

    # =====================================================
    # LEAVE
    # =====================================================

    @discord.ui.button(
        label="Leave",
        emoji="🔌",
        style=discord.ButtonStyle.danger,
        custom_id="music:leave",
    )
    async def leave(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        await interaction.response.defer()

        guild = interaction.guild

        if guild is None:
            return

        state = self.cog.get_state(self.guild_id)

        # Vide complètement le lecteur
        reset_state(state)

        voice_client = guild.voice_client

        if voice_client is not None:
            await voice_client.disconnect()

        # Salon musique : l'embed reste, en « Aucune musique en cours ». Sinon il est supprimé.
        await self.cog.close_player(guild)
