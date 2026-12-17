import discord

from discord import app_commands

import config
from utils.checks import channel_only

from ..player.state import reset_state


class StopCommand:

    # =========================================================
    # STOP
    # =========================================================

    @app_commands.command(
        name="stop",
        description="Arrête la musique et vide la file d'attente.",
    )
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def stop(
        self,
        interaction: discord.Interaction,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        if interaction.guild is None:
            await interaction.delete_original_response()
            return

        state = self.get_state(interaction.guild.id)

        # On vide d'abord la queue pour empêcher
        # le lancement d'un autre morceau.
        reset_state(state)

        voice_client = interaction.guild.voice_client

        if voice_client is not None:

            if voice_client.is_playing() or voice_client.is_paused():
                voice_client.stop()

        state.current = None

        # Actualise uniquement le player principal
        await self.update_player_message(interaction.guild)

        # Aucune réponse visible
        try:
            await interaction.delete_original_response()
        except discord.NotFound:
            pass
