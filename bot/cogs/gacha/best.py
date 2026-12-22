"""/meilleures-cartes : les persos les plus populaires d'AniList (les meilleures cartes du gacha), 10 par page,
avec leur rareté et qui les possède sur le serveur. Une page = une requête AniList, gardée 6 h en mémoire."""
import asyncio
import time

import aiohttp
import discord

from services.i18n import t

from .anilist import API_URL, TIMEOUT, AniListUnavailable, Character, parse_character
from .rarity import RARITIES

PAGE_SIZE = 10
CACHE_SECONDS = 6 * 3600
LAST_RANK = max(rarity.last_rank for rarity in RARITIES)
PAGE_QUERY = """
query ($page: Int, $size: Int) {
  Page(page: $page, perPage: $size) {
    characters(sort: FAVOURITES_DESC) {
      id name { full } image { large } siteUrl
      media(perPage: 1, sort: POPULARITY_DESC) { nodes { title { romaji english } } }
    }
  }
}
"""
_cache: dict[int, tuple[float, list[Character]]] = {}


async def best_page(page: int) -> list[Character]:
    """Les persos classés de page × 10 + 1 à page × 10 + 10 (page 0 = les 10 plus aimés)."""
    cached = _cache.get(page)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            variables = {"page": page + 1, "size": PAGE_SIZE}
            async with session.post(API_URL, json={"query": PAGE_QUERY, "variables": variables}) as response:
                if response.status != 200:
                    raise AniListUnavailable(f"AniList a répondu {response.status}")
                data = await response.json()
    except (aiohttp.ClientError, asyncio.TimeoutError) as error:
        raise AniListUnavailable(str(error)) from error
    characters = [parse_character(raw) for raw in ((data.get("data") or {}).get("Page") or {}).get("characters") or []]
    if not characters:
        raise AniListUnavailable(f"Aucun perso à la page {page}")
    _cache[page] = (time.monotonic(), characters)
    return characters


def rarity_at(rank: int):
    return next(r for r in RARITIES if r.first_rank <= rank <= r.last_rank)


def best_embed(characters: list[Character], owners: dict[int, int], page: int, language: str) -> discord.Embed:
    first = page * PAGE_SIZE + 1
    lines = []
    for rank, character in enumerate(characters, start=first):
        owner = owners.get(character.id)
        where = t(language, "gacha.best_owner", user=f"<@{owner}>") if owner else t(language, "gacha.best_free")
        anime = f" — *{character.anime}*" if character.anime else ""
        lines.append(f"`#{rank}` {rarity_at(rank).emoji} **{character.name}**{anime} · {where}")
    rarity = rarity_at(first)
    embed = discord.Embed(title=t(language, "gacha.best_title"), description="\n".join(lines), color=rarity.color)
    if characters and characters[0].image:
        embed.set_thumbnail(url=characters[0].image)
    embed.set_footer(text=t(language, "gacha.best_footer", first=first, last=first + len(characters) - 1,
                            total=f"{LAST_RANK:,}".replace(",", " "), rarity=rarity.name(language)))
    return embed
