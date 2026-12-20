import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .draw import card_data
from .rarity import BY_KEY, RARITIES, Rarity
from .roll import card_embed, xp_line

FUSION_COST = 5  # persos différents d'une rareté pour un perso libre de la rareté au-dessus

# Mythique : rien au-dessus, on ne peut pas fusionner
FUSIBLE = [rarity for rarity in RARITIES if rarity is not RARITIES[0]]


def upgrade(rarity: Rarity) -> Rarity:
    """La rareté juste au-dessus (RARITIES va de la plus rare à la plus commune)."""
    return RARITIES[RARITIES.index(rarity) - 1]


class FusionView(discord.ui.View):
    """Confirmation (privée, 1 min) : les persos sacrifiés sont affichés avant."""

    def __init__(self, cog, source: Rarity, cards: list[dict], language: str):
        super().__init__(timeout=60)
        self.cog, self.source, self.cards, self.language = cog, source, cards, language

    @discord.ui.button(emoji="🔥", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        cog, member, language, source = self.cog, interaction.user, self.language, self.source
        target = upgrade(source)
        await interaction.response.edit_message(content=t(language, "xp_reset.working"), view=None)

        picked = await cog._pick(member.guild.id, target, free_only=True)
        fused = picked is not None and await cog.bot.database.fuse_gacha_cards(
            member.guild.id, member.id, source.key, [card["characterid"] for card in self.cards],
            card_data(picked[0], target, picked[1]))
        if not fused:  # AniList en panne, ou persos échangés entre-temps : rien n'a bougé
            await interaction.edit_original_response(content=t(language, "gacha.fusion_unavailable"))
            return

        character, rank = picked
        xp = await cog._reward(member, target, interaction.channel)
        await interaction.edit_original_response(content=t(language, "gacha.fusion_ok"))
        intro = t(language, "gacha.fusion_done", user=member.mention, cost=FUSION_COST,
                  source=f"{source.emoji} {source.name(language)}", target=f"{target.emoji} {target.name(language)}")
        await interaction.followup.send(intro, embed=card_embed(character, target, rank, language, xp_line(xp)))

    @discord.ui.button(emoji="✖️", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=t(self.language, "xp_reset.cancelled"), view=None)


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
        cards = await self.bot.database.gacha_fusion_cards(guild_id, member.id, source.key, FUSION_COST)

        if len(cards) < FUSION_COST:
            await interaction.response.send_message(
                t(language, "gacha.fusion_missing", count=len(cards), cost=FUSION_COST, rarity=source.name(language)),
                ephemeral=True,
            )
            return

        names = "\n".join(f"• {card['name']} — *{card['anime'] or '?'}*" for card in cards)
        question = t(language, "gacha.fusion_confirm", cost=FUSION_COST, rarity=source.name(language),
                     target=upgrade(source).name(language), names=names)
        await interaction.response.send_message(question, view=FusionView(self, source, cards, language), ephemeral=True)
