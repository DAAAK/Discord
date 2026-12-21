import discord


class VoiceCheckMixin:

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:

        guild = interaction.guild

        if guild is None:
            return False

        # User must be a member of the server
        if not isinstance(interaction.user, discord.Member):
            return False

        # Historique, paroles et playlist : pour tout le monde, même hors du vocal
        if (interaction.data or {}).get("custom_id") in ("music:history", "music:lyrics", "music:playlist"):
            return True

        voice_client = guild.voice_client

        # Bot is not connected to voice
        if voice_client is None or voice_client.channel is None:

            await interaction.response.send_message(
                "❌ Le bot n'est connecté à aucun salon vocal.",
                ephemeral=True,
            )
            return False

        # User is not in a voice channel
        if interaction.user.voice is None or interaction.user.voice.channel is None:

            await interaction.response.send_message(
                "❌ Tu dois être dans le salon vocal du bot "
                "pour utiliser le player.",
                ephemeral=True,
            )
            return False

        # User is in another voice channel
        if interaction.user.voice.channel.id != voice_client.channel.id:

            await interaction.response.send_message(
                "❌ Tu dois être dans le même salon vocal "
                "que le bot pour utiliser le player.",
                ephemeral=True,
            )
            return False

        return True
