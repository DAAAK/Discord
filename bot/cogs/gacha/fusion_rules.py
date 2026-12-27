"""Règles de la fusion : 5 persos différents d'une rareté contre un perso libre de la rareté au-dessus
(jusqu'à Légendaire : un Mythique ne s'obtient jamais par fusion)."""
import discord

from services.i18n import t
from services.quests import track

from .draw import card_data
from .rarity import RARITIES, Rarity
from .roll import card_embed, xp_line

FUSION_COST = 5

# Mythique : rien au-dessus. Légendaire : pas de fusion non plus, les Mythiques ne s'obtiennent qu'au tirage.
FUSIBLE = RARITIES[2:]


def upgrade(rarity: Rarity) -> Rarity:
    """La rareté juste au-dessus (RARITIES va de la plus rare à la plus commune)."""
    return RARITIES[RARITIES.index(rarity) - 1]


async def fuse(cog, interaction: discord.Interaction, source: Rarity, cards: list[dict], language: str) -> None:
    """Fond ces persos (la réponse à l'interaction est déjà faite) et annonce le perso obtenu."""
    member, target = interaction.user, upgrade(source)
    picked = await cog._pick(member.guild.id, target, free_only=True)
    fused = picked is not None and await cog.bot.database.fuse_gacha_cards(
        member.guild.id, member.id, source.key, [card["characterid"] for card in cards],
        card_data(picked[0], target, picked[1]))
    if not fused:  # AniList en panne, ou persos échangés entre-temps : rien n'a bougé
        await interaction.edit_original_response(content=t(language, "gacha.fusion_unavailable"))
        return

    character, rank = picked
    xp = await cog._reward(member, target, interaction.channel)
    await track(cog.bot, member.guild.id, member.id, "fusion", 1, interaction.channel)
    await interaction.edit_original_response(content=t(language, "gacha.fusion_ok"))
    intro = t(language, "gacha.fusion_done", user=member.mention, cost=FUSION_COST,
              source=f"{source.emoji} {source.name(language)}", target=f"{target.emoji} {target.name(language)}")
    await interaction.followup.send(intro, embed=card_embed(character, target, rank, language, xp_line(xp)))
