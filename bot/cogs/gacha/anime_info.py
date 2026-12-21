"""L'anime d'un perso sur AniList : son titre (le même que celui des cartes), son affiche et son trio
légendaire, les 3 persos les plus populaires de l'anime (nombre de favoris)."""
import asyncio
from dataclasses import dataclass, field

import aiohttp

from .anilist import API_URL, TIMEOUT, AniListUnavailable

QUERY = """
query ($id: Int) {
  Character(id: $id) {
    media(perPage: 1, sort: POPULARITY_DESC) { nodes {
      title { romaji english } coverImage { large }
      characters(sort: FAVOURITES_DESC, perPage: 3) { nodes { id name { full } image { large } } }
    } }
  }
}
"""


@dataclass
class AnimeInfo:
    title: str
    cover: str | None
    trio: list[dict] = field(default_factory=list)  # [{id, name, image}] du plus populaire au 3e


def parse_anime(raw: dict) -> AnimeInfo | None:
    nodes = (((raw.get("data") or {}).get("Character") or {}).get("media") or {}).get("nodes") or []
    if not nodes:
        return None
    media = nodes[0]
    title = media.get("title") or {}
    trio = [{"id": c["id"], "name": (c.get("name") or {}).get("full") or "?", "image": (c.get("image") or {}).get("large")}
            for c in ((media.get("characters") or {}).get("nodes") or [])]
    name = title.get("english") or title.get("romaji")
    return AnimeInfo(name, (media.get("coverImage") or {}).get("large"), trio) if name else None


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
