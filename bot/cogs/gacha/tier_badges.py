"""Ce que /collection affiche des paliers : l'emoji du palier (et 👑 pour le n°1) devant chaque anime, les titres du
membre, et sur la page d'un anime sa place (« 🥇 Expert de One Piece · 21 persos · n°1 👑 »)."""
from services.i18n import t

from .tiers import CROWN, TIERS, gacha_options, option_key, tier_for, title


def crown_minimum(options: dict) -> int:
    """Persos qu'il faut au n°1 d'un anime pour la couronne : le premier palier (Bronze)."""
    return max(1, options.get(option_key(TIERS[0], "Count"), 1))


async def collection_badges(bot, guild_id: int, user_id: int, counts: list[tuple[str, int]],
                            language: str) -> tuple[dict[str, str], list[str]]:
    """({anime: « 🥇👑 »}, [« 🥇 Expert de One Piece 👑 », …])"""
    options = await gacha_options(bot, guild_id)
    leaders = await bot.database.gacha_anime_leaders(guild_id, crown_minimum(options))
    badges, titles = {}, []
    for anime, count in counts:
        tier = tier_for(count, options)
        crowned = leaders.get(anime, (None,))[0] == user_id
        if tier or crowned:
            badges[anime] = (tier["emoji"] if tier else "") + (CROWN if crowned else "") + " "
        if tier:
            titles.append(title(language, tier, anime) + (f" {CROWN}" if crowned else ""))
    return badges, titles


async def anime_standing(bot, guild_id: int, user_id: int, anime: str, language: str) -> str:
    """La place du membre sur cet anime, et ce qu'il lui manque pour le palier suivant."""
    options = await gacha_options(bot, guild_id)
    count = await bot.database.gacha_anime_count(guild_id, user_id, anime)
    collectors = await bot.database.gacha_anime_collectors(guild_id, anime, 50)
    place = next((index + 1 for index, (user, _) in enumerate(collectors) if user == user_id), None)
    tier = tier_for(count, options)
    parts = [title(language, tier, anime) if tier else t(language, "tiers.no_tier")]
    parts.append(t(language, "tiers.count", count=count))
    if place:
        parts.append(f"n°{place}" + (f" {CROWN}" if place == 1 and count >= crown_minimum(options) else ""))
    upcoming = next((step for step in TIERS if options.get(option_key(step, "Count"), 0) > count), None)
    if upcoming:
        missing = options[option_key(upcoming, "Count")] - count
        parts.append(t(language, "tiers.next", missing=missing, tier=f"{upcoming['emoji']} "
                       + (upcoming["labelEn"] if language == "en" else upcoming["label"])))
    return " · ".join(parts)
