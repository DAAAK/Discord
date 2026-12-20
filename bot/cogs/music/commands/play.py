import asyncio

import discord

from discord import app_commands

from utils.checks import channel_only

from ..suggest import play_suggestions


class PlayCommand:

    # =========================================================
    # PLAY
    # =========================================================

    @app_commands.command(
        name="play",
        description=("Joue une musique ou l'ajoute " "à la file d'attente."),
    )
    @app_commands.describe(recherche="Nom de la musique ou URL YouTube")
    @app_commands.autocomplete(recherche=play_suggestions)
    @channel_only("music")
    async def play(
        self,
        interaction: discord.Interaction,
        recherche: str,
    ) -> None:

        voice_channel = await self.get_requester_voice_channel(interaction)

        if voice_channel is None:
            return

        await interaction.response.defer()

        voice_client = await self.join_play_channel(interaction, voice_channel)

        if voice_client is None:
            return

        # Recherche
        try:
            track = await asyncio.to_thread(
                self.search_track,
                recherche,
                interaction.user.id,
            )

        except Exception as error:
            print(f"❌ yt-dlp : {error}")
            await interaction.followup.send(
                "❌ Impossible de trouver " "cette musique."
            )
            return

        state = self.get_state(interaction.guild.id)

        state.text_channel_id = interaction.channel_id

        # Est-ce qu'un morceau joue déjà ?
        already_playing = (
            voice_client.is_playing()
            or voice_client.is_paused()
            or state.current is not None
        )

        # Une demande manuelle prend la priorité
        # sur les anciennes recommandations DJ.
        if state.dj_mode:

            # L'ancien morceau préchargé n'est plus utile.
            state.dj_prefetched_track = None

            # Annule également une recherche DJ
            # qui serait encore en cours.
            if state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():
                state.dj_prefetch_task.cancel()

            state.dj_prefetch_task = None

        state.queue.append(track)

        if already_playing:
            # Le morceau est simplement ajouté à la queue :
            # aucun nouvel embed/message n'est envoyé.
            await self.update_player_message(interaction.guild)
        else:
            # Premier morceau :
            # play_next() créera / actualisera le player principal.
            await self.play_next(interaction.guild)

        # On valide l'interaction Discord sans polluer le salon.
        try:
            await interaction.delete_original_response()
        except discord.NotFound:
            pass
