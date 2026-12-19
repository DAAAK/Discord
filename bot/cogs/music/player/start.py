import asyncio

import discord

import config

from ..constants import FFMPEG_OPTIONS
from ..ffmpeg_input import ffmpeg_input_options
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

            # Chaque morceau joué devient la nouvelle
            # référence du DJ.
            #
            # Donc si quelqu'un ajoute manuellement
            # Ninho après Himra, le DJ s'adaptera à Ninho.
            state.dj_seed = track

            if track.webpage_url:
                self.add_to_dj_history(state, track.webpage_url)

            # EXTRACTION AUDIO
            try:
                stream_url, headers = await asyncio.to_thread(extract_stream, track.query, track.title)

                source = discord.FFmpegOpusAudio(
                    stream_url,
                    executable=config.FFMPEG_PATH,
                    before_options=f"{ffmpeg_input_options(headers)} {FFMPEG_OPTIONS['before_options']}",
                    options=FFMPEG_OPTIONS["options"],
                )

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

                # PREFETCH DU PROCHAIN MORCEAU DJ
                if state.dj_mode:
                    # Le morceau qui vient de commencer est
                    # maintenant la référence musicale du DJ.
                    state.dj_seed = track

                    # L'ancien prefetch ne doit plus être utilisé.
                    state.dj_prefetched_track = None
                    self.start_dj_prefetch(guild)

            except Exception as error:
                print(f"❌ Lecture Discord : {error}")
                state.current = None
                asyncio.create_task(self.play_next(guild))
