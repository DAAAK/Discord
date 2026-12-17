import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..player.state import reset_state


class LeaveCommand:

    # =========================================================
    # LEAVE
    # =========================================================

    @app_commands.command(
        name="leave",
        description="Déconnecte le bot du salon vocal.",
    )
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def leave(
        self,
        interaction: discord.Interaction,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        if interaction.guild is None:
            await interaction.delete_original_response()
            return

        state = self.get_state(interaction.guild.id)

        reset_state(state)

        voice_client = interaction.guild.voice_client

        if voice_client is not None:
            await voice_client.disconnect()

        # Supprime le player principal
        if state.player_message is not None:

            try:
                await state.player_message.delete()

            except discord.NotFound:
                pass

            except discord.HTTPException as error:
                print(f"❌ Suppression player : {error}")

        state.player_message = None
        state.text_channel_id = None

        # Aucun message de confirmation
        try:
            await interaction.delete_original_response()
        except discord.NotFound:
            pass
