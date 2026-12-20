import discord

from discord import app_commands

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
    @channel_only("music")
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

        # Salon musique : l'embed reste, en « Aucune musique en cours ». Sinon il est supprimé.
        await self.close_player(interaction.guild)

        # Aucun message de confirmation
        try:
            await interaction.delete_original_response()
        except discord.NotFound:
            pass
