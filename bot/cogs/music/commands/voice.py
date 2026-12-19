from typing import Optional

import discord

from services.i18n import t


class PlayVoiceMixin:

    async def get_requester_voice_channel(
        self,
        interaction: discord.Interaction,
    ) -> Optional[discord.abc.Connectable]:
        """Vérifications initiales de /play (avant defer)."""

        if interaction.guild is None:
            await interaction.response.send_message(
                "❌ Cette commande doit être " "utilisée dans un serveur.",
                ephemeral=True,
            )
            return None

        # Le blind test utilise le vocal : la musique attend la fin de la partie.
        if interaction.guild.id in getattr(self.bot, "blindtests", {}):
            language = await self.bot.guild_settings.language(interaction.guild.id)
            await interaction.response.send_message(t(language, "blindtest.music_blocked"), ephemeral=True)
            return None

        if not isinstance(
            interaction.user,
            discord.Member,
        ):
            await interaction.response.send_message(
                "❌ Impossible de récupérer " "ton salon vocal.",
                ephemeral=True,
            )
            return None

        if interaction.user.voice is None or interaction.user.voice.channel is None:
            await interaction.response.send_message(
                "❌ Tu dois être dans " "un salon vocal.",
                ephemeral=True,
            )
            return None

        return interaction.user.voice.channel

    async def join_play_channel(
        self,
        interaction: discord.Interaction,
        voice_channel: discord.abc.Connectable,
    ) -> Optional[discord.VoiceProtocol]:
        """Connexion au vocal pour /play (après defer)."""

        voice_client = interaction.guild.voice_client

        if voice_client is None:

            try:
                voice_client = await voice_channel.connect()

            except Exception as error:
                print(f"❌ Connexion vocal : {error}")

                await interaction.followup.send(
                    "❌ Je n'arrive pas à rejoindre " "le salon vocal."
                )
                return None

        elif voice_client.channel != voice_channel:

            await interaction.followup.send(
                "❌ Je suis déjà utilisé dans " "un autre salon vocal.",
                ephemeral=True,
            )
            return None

        return voice_client
