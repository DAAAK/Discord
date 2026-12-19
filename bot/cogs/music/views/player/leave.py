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

        # Supprime complètement l'embed/player
        if state.player_message is not None:

            try:
                await state.player_message.delete()

            except discord.NotFound:
                pass

            except discord.HTTPException as error:
                print(f"❌ Suppression player : {error}")

        # Important :
        # on oublie l'ancien message pour que
        # le prochain /play en crée un nouveau.
        state.player_message = None
        state.text_channel_id = None
