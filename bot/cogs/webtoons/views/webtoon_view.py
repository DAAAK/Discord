import discord

from cogs.webtoons.views.embed import WebtoonEmbedMixin
from cogs.webtoons.views.pages import WebtoonPagesMixin


class WebtoonView(WebtoonPagesMixin, WebtoonEmbedMixin, discord.ui.View):

    STATUS_ORDER = ["To Read", "On Going", "Up to Date", "Done"]

    STATUS_DISPLAY = {
        "To Read": "🔴 To Read",
        "On Going": "🟠 On Going",
        "Up to Date": "🟡 Up to Date",
        "Done": "🟢 Done",
    }

    def __init__(self, webtoons: list[tuple[str, int, str]]):
        super().__init__(timeout=None)

        self.webtoons = webtoons
        self.pages = self.build_pages()
        self.page = 0

        self.update_buttons()

    # =====================================================
    # BUTTONS
    # =====================================================

    def update_buttons(self) -> None:

        self.previous_button.disabled = self.page == 0

        self.next_button.disabled = self.page >= len(self.pages) - 1

    # =====================================================
    # PREVIOUS
    # =====================================================

    @discord.ui.button(
        label="← Previous",
        style=discord.ButtonStyle.primary,
        custom_id="webtoons:previous",
    )
    async def previous_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:

        if self.page > 0:
            self.page -= 1

        self.update_buttons()

        await interaction.response.edit_message(embed=self.create_embed(), view=self)

    # =====================================================
    # NEXT
    # =====================================================

    @discord.ui.button(
        label="Next →", style=discord.ButtonStyle.primary, custom_id="webtoons:next"
    )
    async def next_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:

        if self.page < len(self.pages) - 1:
            self.page += 1

        self.update_buttons()

        await interaction.response.edit_message(embed=self.create_embed(), view=self)
