import asyncio

from typing import Callable, Optional

import discord


class AfterPlayingMixin:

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

            future = asyncio.run_coroutine_threadsafe(
                self.track_finished(guild),
                self.bot.loop,
            )

            try:
                future.result()
            except Exception as future_error:
                print("❌ Erreur passage au " "morceau suivant : " f"{future_error}")

        return after_playing
