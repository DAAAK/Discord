import asyncio

from typing import Callable, Optional

import discord


EARLY_END = 10  # secondes avant la fin : en deçà, le morceau a été coupé


class AfterPlayingMixin:

    def log_track_end(self, guild: discord.Guild, error: Optional[Exception]) -> None:
        state = self.get_state(guild.id)
        track, voice = state.current, guild.voice_client
        position = getattr(voice.source, "position", None) if voice is not None else None

        if track is None or position is None or not track.duration:
            return

        if state.skip_requested:
            print(f"⏭️ Skip de « {track.title} » à {self.format_duration(int(position))}.")
        elif position < track.duration - EARLY_END:
            print(f"⚠️ « {track.title} » coupé à {self.format_duration(int(position))} sur "
                  f"{self.format_duration(track.duration)} sans skip : flux interrompu (voir les erreurs yt-dlp "
                  f"juste au-dessus){' : ' + str(error) if error else ''}.")

        state.skip_requested = False

    def make_after_playing(
        self,
        guild: discord.Guild,
    ) -> Callable[[Optional[Exception]], None]:
        """Callback appelé par discord.py (thread audio) en fin de morceau."""

        def after_playing(
            error: Optional[Exception],
        ) -> None:

            if error:
                print("❌ Erreur lecture audio : " f"{error}")

            # Pourquoi le morceau s'arrête : fin normale, skip, ou flux coupé (yt-dlp / FFmpeg)
            self.log_track_end(guild, error)

            future = asyncio.run_coroutine_threadsafe(
                self.track_finished(guild),
                self.bot.loop,
            )

            try:
                future.result()
            except Exception as future_error:
                print("❌ Erreur passage au " "morceau suivant : " f"{future_error}")

        return after_playing
