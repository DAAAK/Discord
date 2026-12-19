import discord

from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from ..autocomplete import guild_playlist_autocomplete


class PlaylistPlayCommand:

    # =========================================================
    # PLAY
    # =========================================================

    @app_commands.command(
        name="playlist-play",
        description="Ajoute une de tes playlists au lecteur.",
    )
    @app_commands.describe(playlist="Playlist à écouter")
    @app_commands.autocomplete(playlist=guild_playlist_autocomplete)
    @channel_only("music")
    async def playlist_play(
        self,
        interaction: discord.Interaction,
        playlist: str,
    ) -> None:

        guild = interaction.guild

        if guild is None:
            return

        if not isinstance(interaction.user, discord.Member):
            return

        # Le blind test utilise le vocal : la musique attend la fin de la partie.
        if guild.id in getattr(self.bot, "blindtests", {}):
            language = await self.bot.guild_settings.language(guild.id)
            await interaction.response.send_message(t(language, "blindtest.music_blocked"), ephemeral=True)
            return

        # Vérifie le vocal de l'utilisateur
        if interaction.user.voice is None or interaction.user.voice.channel is None:
            await interaction.response.send_message("❌ Tu dois être dans un salon vocal.", ephemeral=True)
            return

        user_voice_channel = interaction.user.voice.channel

        music = self.get_music_cog()

        if music is None:
            await interaction.response.send_message(
                "❌ Le système de musique est indisponible.",
                ephemeral=True,
            )
            return

        db_playlist = await self.db.get_guild_playlist(guild.id, playlist)

        if db_playlist is None:
            await interaction.response.send_message(
                "❌ Cette playlist n'existe pas.",
                ephemeral=True,
            )
            return

        tracks = await self.db.get_playlist_tracks(db_playlist["id"])

        if not tracks:
            await interaction.response.send_message(
                f"📭 **{db_playlist['name']}** est vide.",
                ephemeral=True,
            )
            return

        voice_client = await self.connect_playlist_voice(
            interaction, guild, user_voice_channel
        )

        if voice_client is None:
            return

        # On prépare la queue existante
        state = music.get_state(guild.id)
        state.text_channel_id = interaction.channel_id

        playlist_tracks = self.build_music_tracks(tracks, interaction.user.id)

        # Ajout à LA queue Music existante
        state.playlist_mode = True
        state.shuffle_enabled = False
        state.queue.extend(playlist_tracks)

        await interaction.response.defer(ephemeral=True)

        await self.start_playlist(
            interaction, music, guild, voice_client, db_playlist, playlist_tracks
        )
