import discord

from discord import app_commands

from utils.checks import channel_only


class ControlCommands:

    # =========================================================
    # PAUSE
    # =========================================================

    @app_commands.command(
        name="pause",
        description="Met la musique en pause.",
    )
    @channel_only("music")
    async def pause(self, interaction: discord.Interaction) -> None:

        if interaction.guild is None:
            await interaction.response.send_message(
                "❌ Commande indisponible.", ephemeral=True
            )
            return

        voice_client = interaction.guild.voice_client

        if voice_client is None or not voice_client.is_playing():
            await interaction.response.send_message(
                "❌ Aucune musique n'est " "en cours de lecture.", ephemeral=True
            )
            return

        voice_client.pause()

        await interaction.response.send_message("⏸️ Musique en pause.")

    # =========================================================
    # RESUME
    # =========================================================

    @app_commands.command(
        name="resume",
        description="Reprend la musique.",
    )
    @channel_only("music")
    async def resume(self, interaction: discord.Interaction) -> None:

        if interaction.guild is None:
            await interaction.response.send_message(
                "❌ Commande indisponible.", ephemeral=True
            )
            return

        voice_client = interaction.guild.voice_client

        if voice_client is None or not voice_client.is_paused():
            await interaction.response.send_message(
                "❌ La musique n'est " "pas en pause.", ephemeral=True
            )
            return

        voice_client.resume()

        await interaction.response.send_message("▶️ Lecture reprise.")

    # =========================================================
    # SKIP
    # =========================================================

    @app_commands.command(
        name="skip",
        description="Passe au morceau suivant.",
    )
    @channel_only("music")
    async def skip(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer(ephemeral=True)

        if interaction.guild is None:
            await interaction.delete_original_response()
            return

        voice_client = interaction.guild.voice_client

        if voice_client is None or (
            not voice_client.is_playing() and not voice_client.is_paused()
        ):
            await interaction.delete_original_response()
            return

        # stop() déclenche after_playing(),
        # qui lancera automatiquement le suivant.
        self.get_state(interaction.guild.id).skip_requested = True
        voice_client.stop()

        await interaction.delete_original_response()
