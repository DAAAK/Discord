import asyncio
import time

import discord

from ...lyrics.live import follow_lyrics
from ...lyrics.page import LyricsPage

REOPEN_SECONDS = 3  # clics rapprochés : on garde la page déjà ouverte au lieu d'en relancer une

# Une seule page de paroles en direct par membre : un nouveau clic remplace l'ancienne
_pages: dict[tuple[int, int], tuple[float, asyncio.Task]] = {}


class LyricsButton:

    # =====================================================
    # PAROLES EN DIRECT
    # =====================================================

    @discord.ui.button(
        label="Paroles",
        emoji="🎤",
        style=discord.ButtonStyle.secondary,
        custom_id="music:lyrics",
    )
    async def lyrics(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        guild = interaction.guild

        if guild is None or self.cog.get_state(self.guild_id).current is None:
            await interaction.response.send_message("📭 Aucune musique en cours.", ephemeral=True)
            return

        key = (guild.id, interaction.user.id)
        opened_at, previous = _pages.get(key, (0.0, None))

        if previous is not None and not previous.done() and time.monotonic() - opened_at < REOPEN_SECONDS:
            await interaction.response.send_message("🎤 Ta page de paroles est déjà ouverte.", ephemeral=True)
            return

        # Page visible seulement par celui qui clique ; pas besoin d'être dans le vocal (voir checks.py)
        await interaction.response.defer(ephemeral=True, thinking=True)

        if previous is not None:
            previous.cancel()

        page = LyricsPage(guild.id, interaction.user.id)
        task = asyncio.create_task(follow_lyrics(self.cog, guild, interaction, page))
        _pages[key] = (time.monotonic(), task)
        task.add_done_callback(lambda done: _pages.get(key, (0, None))[1] is done and _pages.pop(key))
