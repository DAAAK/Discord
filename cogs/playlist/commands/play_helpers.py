from typing import Optional

import discord

from cogs.music import MusicCog, MusicTrack


class PlaylistPlayHelpers:

    async def connect_playlist_voice(
        self,
        interaction: discord.Interaction,
        guild: discord.Guild,
        user_voice_channel: discord.abc.Connectable,
    ) -> Optional[discord.VoiceProtocol]:
        """Connexion vocale ; None si la commande doit s'arrêter."""

        voice_client = guild.voice_client

        if voice_client is None:

            try:
                voice_client = await user_voice_channel.connect()

            except Exception as error:
                print(f"❌ Connexion vocal playlist : {error}")

                await interaction.response.send_message(
                    "❌ Impossible de rejoindre ton salon vocal.",
                    ephemeral=True,
                )
                return None

        elif voice_client.channel.id != user_voice_channel.id:

            await interaction.response.send_message(
                "❌ Je suis déjà connecté dans un autre " "salon vocal.",
                ephemeral=True,
            )
            return None

        return voice_client

    @staticmethod
    async def start_playlist(
        interaction: discord.Interaction,
        music: MusicCog,
        guild: discord.Guild,
        voice_client: discord.VoiceProtocol,
        db_playlist,
        playlist_tracks: list[MusicTrack],
    ) -> None:

        state = music.get_state(guild.id)

        # Lance uniquement si rien ne joue
        if (
            voice_client is not None
            and not voice_client.is_playing()
            and not voice_client.is_paused()
            and state.current is None
        ):
            await music.play_next(guild)

        # Actualise le player existant
        await music.update_player_message(guild)

        await interaction.followup.send(
            f"▶️ **{db_playlist['name']}** ajoutée au lecteur "
            f"avec **{len(playlist_tracks)} morceau(x)**.",
            ephemeral=True,
        )

    @staticmethod
    def build_music_tracks(
        tracks: list,
        requester_id: int,
    ) -> list[MusicTrack]:
        """Conversion DB -> MusicTrack."""

        playlist_tracks = []

        for db_track in tracks:

            track = MusicTrack(
                query=db_track["url"],
                title=db_track["title"],
                webpage_url=db_track["url"],
                thumbnail=db_track["thumbnail"],
                duration=db_track["duration"],
                uploader=(db_track["uploader"] or "Inconnu"),
                requester_id=requester_id,
            )

            playlist_tracks.append(track)

        return playlist_tracks
