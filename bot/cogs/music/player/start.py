import asyncio

import discord

from ..constants import FFMPEG_OPTIONS
from ..source import YtdlAudio
from ..ytdl import extract_stream
from .state import GuildMusicState


class TrackStartMixin:

    async def start_next_track(
        self,
        guild: discord.Guild,
        state: GuildMusicState,
    ) -> None:

        async with state.lock:

            voice_client = guild.voice_client

            if voice_client is None:
                state.current = None
                return

            if voice_client.is_playing() or voice_client.is_paused():
                return

            if not state.queue:
                return

            track = state.queue.pop(0)

            state.current = track

            # Chaque morceau demandé par quelqu'un devient la référence du DJ : si quelqu'un ajoute
            # Ninho après Himra, le DJ passe à Ninho. Les morceaux du DJ, eux, ne la changent pas :
            # sinon il dérive d'un son à l'autre (Kaaris → … → M. Pokora).
            if not track.is_dj_track:
                state.dj_seed = track

            self.add_to_dj_history(state, track.title)

            # EXTRACTION AUDIO
            try:
                info = await asyncio.to_thread(extract_stream, track.query, track.title)
                source = YtdlAudio(info, options=FFMPEG_OPTIONS["options"])
                source.track = track  # paroles en direct : à quel morceau correspond la position
                # Morceau du DJ (choisi sur Deezer) : le lien YouTube n'est connu qu'ici
                track.webpage_url = track.webpage_url or info.get("webpage_url")

            except Exception as error:
                print("❌ Impossible de préparer " f"{track.title} : {error}")
                state.current = None
                asyncio.create_task(self.play_next(guild))
                return

            # FIN AUDIO
            after_playing = self.make_after_playing(guild)

            # PLAY
            try:
                voice_client.play(source, after=after_playing)

                await self.update_player_message(guild)
                await self.record_history(guild, track)

                # PREFETCH DU PROCHAIN MORCEAU DJ
                if state.dj_mode:
                    # Nouvelle référence (morceau demandé) : l'ancien prefetch ne colle plus.
                    if not track.is_dj_track:
                        state.dj_prefetched_track = None
                    self.start_dj_prefetch(guild)

            except Exception as error:
                print(f"❌ Lecture Discord : {error}")
                state.current = None
                asyncio.create_task(self.play_next(guild))
