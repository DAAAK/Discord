"""Paliers de collection par anime : plus un membre a de persos d'un même anime, plus il a de bonus sur cet anime.
Paliers dans shared/gacha.json (Bronze, Argent, Or, Diamant), seuils et bonus réglables sur le site (onglet Gacha,
réglages tier<Palier><Bonus> du module gacha). Bonus d'un palier, sur son anime :
  Count : persos qu'il faut          Affinity : % de chances qu'un /gacha tombe sur un perso libre de l'anime
  Priority : s de priorité au claim  Royalty : pièces en plus quand quelqu'un tire un de ses persos
  FusionAnime : % qu'une fusion de 5 persos de l'anime donne un perso de l'anime
  FusionJump : % qu'une fusion saute une rareté   ClaimCut : % de délai de claim en moins pour un perso de l'anime
  Quiz : % de pièces en plus aux quiz sur l'anime  Coins, Tickets, Spins : prime donnée une fois en atteignant le palier
Le n°1 d'un anime (au moins le palier Bronze) a la couronne 👑."""
import json
from pathlib import Path

TIERS: list[dict] = json.loads((Path(__file__).resolve().parents[3] / "shared" / "gacha.json")
                               .read_text(encoding="utf-8"))["tiers"]
BONUSES = ("Count", "Affinity", "Priority", "Royalty", "FusionAnime", "FusionJump", "ClaimCut", "Quiz", "Coins",
           "Tickets", "Spins")
CROWN = "👑"


def option_key(tier: dict, bonus: str) -> str:
    """bronze, Count → tierBronzeCount"""
    return f"tier{tier['key'].capitalize()}{bonus}"


def tier_for(count: int, options: dict) -> dict | None:
    """Le plus haut palier atteint avec `count` persos (None : aucun). Un seuil à 0 désactive le palier."""
    reached = None
    for tier in TIERS:
        needed = options.get(option_key(tier, "Count"), 0)
        if 0 < needed <= count:
            reached = tier
    return reached


def bonus(options: dict, tier: dict | None, name: str) -> int:
    return max(0, int(options.get(option_key(tier, name), 0))) if tier else 0


def tier_label(language: str, tier: dict) -> str:
    """« 🥈 Argent »"""
    return f"{tier['emoji']} {tier['labelEn'] if language == 'en' else tier['label']}"


def title(language: str, tier: dict, anime: str) -> str:
    """« 🥈 Passionné de One Piece »"""
    return f"{tier['emoji']} " + (tier["titleEn"] if language == "en" else tier["title"]).format(anime=anime)


async def gacha_options(bot, guild_id: int) -> dict:
    return await bot.guild_settings.options(guild_id, "gacha")


async def member_tiers(bot, guild_id: int, user_id: int) -> list[tuple[str, int, dict]]:
    """(anime, persos, palier) des animes où le membre a au moins un palier, les plus fournis d'abord."""
    options = await gacha_options(bot, guild_id)
    counts = await bot.database.gacha_anime_counts(guild_id, user_id)
    return [(anime, count, tier) for anime, count in counts if (tier := tier_for(count, options))]


async def anime_bonus(bot, guild_id: int, user_id: int, anime: str | None, name: str) -> int:
    """Le bonus `name` du membre sur cet anime (0 sans palier)."""
    if not anime or not guild_id:
        return 0
    options = await gacha_options(bot, guild_id)
    count = await bot.database.gacha_anime_count(guild_id, user_id, anime)
    return bonus(options, tier_for(count, options), name)


async def anime_holder(bot, guild_id: int, anime: str | None) -> tuple[int, dict, int] | None:
    """(membre, palier, priorité en s) du plus gros collectionneur de l'anime s'il a une priorité de claim."""
    if not anime:
        return None
    collectors = await bot.database.gacha_anime_collectors(guild_id, anime, 1)
    if not collectors:
        return None
    options = await gacha_options(bot, guild_id)
    user_id, count = collectors[0]
    tier = tier_for(count, options)
    seconds = bonus(options, tier, "Priority")
    return (user_id, tier, seconds) if seconds > 0 else None
