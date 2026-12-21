import asyncio

import discord

from discord import app_commands

from utils.checks import channel_only

from ..dj.radio import artist_suggestions
from ..suggest import play_suggestions
from .favorites import is_favorites


class PlayCommand:

    @app_commands.command(
        name="play",
        description=("Joue une musique ou l'ajoute " "à la file d'attente."),
    )
    @app_commands.describe(
        recherche="Nom de la musique ou URL YouTube (« favoris » : les favoris du serveur)",
        radio="Ou un artiste : le DJ enchaîne ses sons, ses feats et des artistes au style proche",
        artiste="Ou un artiste : uniquement ses sons (feats compris), en continu",
    )
    @app_commands.autocomplete(recherche=play_suggestions, radio=artist_suggestions, artiste=artist_suggestions)
    @channel_only("music")
    async def play(self, interaction: discord.Interaction, recherche: str | None = None,
                   radio: str | None = None, artiste: str | None = None) -> None:

        if not (recherche or radio or artiste):
            await interaction.response.send_message("❌ Donne une musique, une radio ou un artiste.", ephemeral=True)
            return

        voice_channel = await self.get_requester_voice_channel(interaction)

        if voice_channel is None:
            return

        await interaction.response.defer()

        voice_client = await self.join_play_channel(interaction, voice_channel)

        if voice_client is None:
            return

        if artiste or radio:  # priorité : artiste, puis radio, puis recherche
            await self.start_radio(interaction, voice_client, artiste or radio, only_artist=bool(artiste))
            return

        if is_favorites(recherche):
            await self.play_favorites(interaction)
            return

        try:
            track = await asyncio.to_thread(self.search_track, recherche, interaction.user.id)
        except Exception as error:
            print(f"❌ yt-dlp : {error}")
            await interaction.followup.send("❌ Impossible de trouver cette musique.")
            return

        state = self.get_state(interaction.guild.id)

        state.text_channel_id = interaction.channel_id

        already_playing = (
            voice_client.is_playing()
            or voice_client.is_paused()
            or state.current is not None
        )

        # Une demande manuelle prend la priorité sur les anciennes recommandations DJ :
        # le morceau préchargé et une recherche DJ en cours ne servent plus.
        if state.dj_mode:
            state.dj_prefetched_track = None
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

        try:  # valide l'interaction sans polluer le salon
            await interaction.delete_original_response()
        except discord.NotFound:
            pass
