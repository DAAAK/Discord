import asyncio

import discord

from ...lyrics.live import follow_lyrics

# Une seule page de paroles en direct par membre : un nouveau clic remplace l'ancienne
_pages: dict[tuple[int, int], asyncio.Task] = {}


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

        # Page visible seulement par celui qui clique ; pas besoin d'être dans le vocal (voir checks.py)
        await interaction.response.defer(ephemeral=True, thinking=True)

        key = (guild.id, interaction.user.id)
        if (previous := _pages.get(key)) is not None:
            previous.cancel()

        task = asyncio.create_task(follow_lyrics(self.cog, guild, interaction))
        _pages[key] = task
        task.add_done_callback(lambda done: _pages.get(key) is done and _pages.pop(key))
