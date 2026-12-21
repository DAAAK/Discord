import discord

from ..dj.deezer import DeezerUnavailable
from ..dj.radio import radio_start

NOTICE_SECONDS = 8


class RadioMixin:
    """« /play radio: » (l'artiste puis des artistes proches) et « /play artiste: » (que lui, feats compris)."""

    async def start_radio(self, interaction: discord.Interaction, voice_client, artiste: str,
                          only_artist: bool = False) -> None:
        try:
            start = await radio_start(artiste, interaction.user.id)
        except DeezerUnavailable as error:
            print(f"⚠️ /play radio : Deezer indisponible ({str(error)[:80]})")
            start = None
        if start is None:
            await interaction.edit_original_response(content=f"❌ Artiste introuvable : « {artiste[:80]} ».")
            return

        artist, first = start
        guild = interaction.guild
        state = self.get_state(guild.id)
        state.text_channel_id = interaction.channel_id

        # Le DJ suit maintenant cet artiste ; l'ancienne recommandation préparée ne sert plus
        state.dj_mode = True
        state.dj_seed = first
        state.dj_artist = artist if only_artist else None
        state.dj_prefetched_track = None
        if state.dj_prefetch_task is not None and not state.dj_prefetch_task.done():
            state.dj_prefetch_task.cancel()
        state.dj_prefetch_task = None

        # Jamais de coupure : son premier titre passe devant la file et joue après le son en cours
        # (le bouton ⏭ sert à passer tout de suite)
        state.queue.insert(0, first)
        waiting = voice_client.is_playing() or voice_client.is_paused() or state.current is not None
        if waiting:
            await self.update_player_message(guild)
        else:
            await self.play_next(guild)

        text = f"🎤 Que du **{artist['name']}**" if only_artist else f"📻 Radio **{artist['name']}**"
        when = " : démarre après le son en cours." if waiting else " lancée."
        message = await interaction.edit_original_response(content=text + when)
        await message.delete(delay=NOTICE_SECONDS)
