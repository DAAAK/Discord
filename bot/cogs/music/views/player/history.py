import discord

from ..history import HistoryView, history_embed, page_count

SHOWN = 100  # morceaux consultables (la base en garde 200)


class HistoryButton:

    # =====================================================
    # HISTORIQUE
    # =====================================================

    @discord.ui.button(
        label="Historique",
        emoji="🕘",
        style=discord.ButtonStyle.secondary,
        custom_id="music:history",
    )
    async def history(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        # Visible seulement par celui qui clique ; pas besoin d'être dans le vocal (voir checks.py)
        entries = await self.cog.bot.database.get_music_history(self.guild_id, SHOWN)
        view = HistoryView(interaction.user.id, entries) if page_count(entries) > 1 else discord.utils.MISSING

        await interaction.response.send_message(embed=history_embed(entries), view=view, ephemeral=True)
