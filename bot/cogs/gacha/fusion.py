"""/fusion rarete : 5 persos d'une rareté contre un perso libre de la rareté au-dessus. Avec plus de 5 persos,
le membre choisit lesquels fondre (fusion_view.py). Les persos verrouillés (🔒 de /collection) ne sont pas proposés."""
import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .fusion_rules import FUSIBLE, FUSION_COST, upgrade
from .fusion_view import FusionView
from .rarity import BY_KEY

MAX_CARDS = 500  # persos d'une rareté proposés au choix


class GachaFusionCommand:

    @app_commands.command(name="fusion",
                          description="Fusionne 5 persos d'une rareté en un perso libre de la rareté au-dessus.")
    @app_commands.describe(rarete="La rareté des persos à fusionner")
    @app_commands.choices(rarete=[
        app_commands.Choice(name=f"{rarity.label} → {upgrade(rarity).label}", value=rarity.key) for rarity in FUSIBLE
    ])
    @channel_only("gacha")
    async def fusion(self, interaction: discord.Interaction, rarete: app_commands.Choice[str]) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        source = BY_KEY[rarete.value]
        cards = await self.bot.database.gacha_fusion_cards(guild_id, member.id, source.key, MAX_CARDS)

        if len(cards) < FUSION_COST:
            text = t(language, "gacha.fusion_missing", count=len(cards), cost=FUSION_COST, rarity=source.name(language))
            if locked := await self.bot.database.gacha_locked_count(guild_id, member.id, source.key):
                text += "\n" + t(language, "gacha.fusion_locked", count=locked)
            await interaction.response.send_message(text, ephemeral=True)
            return

        view = FusionView(self, source, cards, language)
        await interaction.response.send_message(view.content(), view=view, ephemeral=True)
