"""Règles de la fusion : 5 persos différents d'une rareté contre un perso libre de la rareté au-dessus
(jusqu'à Légendaire : un Mythique ne s'obtient jamais par fusion). Fusion favorite : 5 persos du même anime
donnent, selon le palier du membre sur cet anime, un perso de cet anime (FusionAnime %) et parfois une rareté
de plus (FusionJump %)."""
import random

import discord

from services.i18n import t
from services.quests import track

from .draw import card_data
from .anilist import Character
from .rarity import RARITIES, Rarity
from .roll import card_embed, xp_line
from .tiers import bonus, gacha_options, tier_for

FUSION_COST = 5

# Mythique : rien au-dessus. Légendaire : pas de fusion non plus, les Mythiques ne s'obtiennent qu'au tirage.
FUSIBLE = RARITIES[2:]


def upgrade(rarity: Rarity) -> Rarity:
    """La rareté juste au-dessus (RARITIES va de la plus rare à la plus commune)."""
    return RARITIES[RARITIES.index(rarity) - 1]


async def favorite(cog, member: discord.Member, source: Rarity, cards: list[dict], rng=random):
    """(rareté obtenue, perso de l'anime ou None, lignes à afficher) selon le palier du membre sur l'anime commun."""
    target, animes = upgrade(source), {card.get("anime") for card in cards}
    anime = animes.pop() if len(animes) == 1 else None
    if not anime:
        return target, None, []
    options, database = await gacha_options(cog.bot, member.guild.id), cog.bot.database
    tier, lines = tier_for(await database.gacha_anime_count(member.guild.id, member.id, anime), options), []
    if RARITIES.index(target) > 1 and rng.random() * 100 < bonus(options, tier, "FusionJump"):
        target = upgrade(target)  # jamais jusqu'à Mythique (index 0)
        lines.append("tiers.fusion_jumped")
    if rng.random() * 100 < bonus(options, tier, "FusionAnime"):
        found = await database.free_anime_characters(member.guild.id, [anime], target.first_rank, target.last_rank, 1)
        if found:
            row = found[0]
            lines.append("tiers.fusion_favorite")
            return target, (Character(row["characterid"], row["name"], row["anime"], row["image"], row["url"]),
                            row["rank"]), lines
    return target, None, lines


async def fuse(cog, interaction: discord.Interaction, source: Rarity, cards: list[dict], language: str) -> None:
    """Fond ces persos (la réponse à l'interaction est déjà faite) et annonce le perso obtenu."""
    member = interaction.user
    target, picked, extra = await favorite(cog, member, source, cards)
    picked = picked or await cog._pick(member.guild.id, target, free_only=True)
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
    lines = [t(language, key, anime=character.anime) for key in extra] + xp_line(xp)
    await interaction.followup.send(intro, embed=card_embed(character, target, rank, language, lines))
