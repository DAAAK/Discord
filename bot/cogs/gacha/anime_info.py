"""L'anime d'un perso sur AniList : son titre (le même que celui des cartes) et son affiche. Le trio légendaire,
lui, vient de la copie du classement (trio.py) : seuls les persos du gacha peuvent en faire partie."""
import asyncio
from dataclasses import dataclass

import aiohttp

from .anilist import API_URL, MEDIA, TIMEOUT, AniListUnavailable, main_media
from .franchises import franchise

FIELDS = "title { romaji english } coverImage { large }"
QUERY = """
query ($id: Int) {
  Character(id: $id) {
    %s
  }
}
""" % (MEDIA % FIELDS)


@dataclass
class AnimeInfo:
    title: str
    cover: str | None


def parse_anime(raw: dict) -> AnimeInfo | None:
    media = main_media((raw.get("data") or {}).get("Character") or {})
    if not media:
        return None
    title = media.get("title") or {}
    name = franchise(title.get("english") or title.get("romaji"))
    return AnimeInfo(name, (media.get("coverImage") or {}).get("large")) if name else None


async def anime_of(character_id: int) -> AnimeInfo | None:
    """L'anime principal du perso (le même choix que pour les cartes : le plus populaire)."""
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.post(API_URL, json={"query": QUERY, "variables": {"id": character_id}}) as response:
                if response.status != 200:
                    raise AniListUnavailable(f"AniList a répondu {response.status}")
                return parse_anime(await response.json())
    except (aiohttp.ClientError, asyncio.TimeoutError) as error:
        raise AniListUnavailable(str(error)) from error
