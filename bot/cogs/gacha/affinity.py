"""Affinité de tirage (bonus Affinity des paliers) : un /gacha a quelques % de chances de tomber sur un perso
encore libre d'un anime que le membre collectionne, de la rareté déjà tirée (les chances des raretés ne changent
pas). Chaque anime a sa chance entière (15 % + 3 % ≈ 17,5 % en tout) : un petit palier n'en réduit pas un gros.
Les persos viennent de la copie en base du classement AniList (ranking.py)."""
import random

from .anilist import Character
from .rarity import Rarity
from .tiers import bonus, gacha_options, member_tiers


async def affinity_pick(bot, guild_id: int, user_id: int, rarity: Rarity, rng=random) -> tuple[Character, int] | None:
    """(perso, rang) d'un de ses animes, si l'affinité joue ; sinon None (tirage normal)."""
    options = await gacha_options(bot, guild_id)
    chances = [(anime, bonus(options, tier, "Affinity")) for anime, _, tier in await member_tiers(bot, guild_id, user_id)]
    chances = [(anime, percent) for anime, percent in chances if percent > 0]
    rng.shuffle(chances)  # chaque anime tente sa chance pleine, dans un ordre au hasard
    for anime, percent in chances:
        if rng.random() * 100 >= percent:
            continue
        found = await bot.database.free_anime_characters(guild_id, [anime], rarity.first_rank, rarity.last_rank, 1)
        if found:
            row = found[0]
            return Character(row["characterid"], row["name"], row["anime"], row["image"], row["url"]), row["rank"]
    return None
