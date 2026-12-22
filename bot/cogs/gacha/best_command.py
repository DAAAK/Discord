"""/meilleures-cartes [rarete] : parcourir les meilleures cartes du gacha (boutons ◀ ▶, 3 minutes)."""
import discord
from discord import app_commands

from services.i18n import t

from .anilist import AniListUnavailable
from .best import LAST_RANK, PAGE_SIZE, best_embed, best_page
from .rarity import BY_KEY, RARITIES

LAST_PAGE = (LAST_RANK - 1) // PAGE_SIZE


async def render(bot, guild_id: int, page: int, language: str) -> discord.Embed:
    characters = await best_page(page)
    owners = await bot.database.gacha_owners(guild_id, [character.id for character in characters])
    return best_embed(characters, owners, page, language)


class BestCardsView(discord.ui.View):
    """Pages des meilleures cartes, pour celui qui a lancé la commande."""

    def __init__(self, bot, viewer_id: int, guild_id: int, page: int, language: str):
        super().__init__(timeout=180)
        self.bot, self.viewer_id, self.guild_id, self.page, self.language = bot, viewer_id, guild_id, page, language
        self.message: discord.Message | None = None
        self._refresh()

    def _refresh(self) -> None:
        self.previous.disabled = self.page <= 0
        self.next.disabled = self.page >= LAST_PAGE

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.viewer_id

    async def _show(self, interaction: discord.Interaction, step: int) -> None:
        try:
            embed = await render(self.bot, self.guild_id, self.page + step, self.language)
        except AniListUnavailable:
            await interaction.response.send_message(t(self.language, "gacha.unavailable"), ephemeral=True)
            return
        self.page += step
        self._refresh()
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, -1)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, 1)

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass


class GachaBestCommand:

    @app_commands.command(name="meilleures-cartes", description="Les meilleures cartes du gacha (persos les plus populaires) et qui les possède.")
    @app_commands.describe(rarete="Commencer à une rareté (Mythique par défaut : les 50 meilleures).")
    @app_commands.choices(rarete=[app_commands.Choice(name=r.label, value=r.key) for r in RARITIES])
    @app_commands.guild_only()
    async def meilleures_cartes(self, interaction: discord.Interaction,
                                rarete: app_commands.Choice[str] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        first = BY_KEY[rarete.value].first_rank if rarete else 1
        page = (first - 1) // PAGE_SIZE
        await interaction.response.defer()
        try:
            embed = await render(self.bot, interaction.guild_id, page, language)
        except AniListUnavailable:
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return
        view = BestCardsView(self.bot, interaction.user.id, interaction.guild_id, page, language)
        view.message = await interaction.followup.send(embed=embed, view=view, wait=True)
