"""Personnages d'anime depuis l'API publique AniList (gratuite, sans clé, 30 requêtes / minute).

AniList ne laisse parcourir que les 5 000 premiers résultats d'un classement : le gacha tire
donc parmi les 5 000 persos les plus populaires (plus que de quoi remplir une collection).
"""
import asyncio
from dataclasses import dataclass

import aiohttp

API_URL = "https://graphql.anilist.co"
TIMEOUT = aiohttp.ClientTimeout(total=10)
QUERY = """
query ($rank: Int) {
  Page(page: $rank, perPage: 1) {
    characters(sort: FAVOURITES_DESC) {
      id name { full } image { large } siteUrl
      media(perPage: 1, sort: POPULARITY_DESC) { nodes { title { romaji english } } }
    }
  }
}
"""


class AniListUnavailable(Exception):
    """AniList ne répond pas (panne, limite de requêtes atteinte...)."""


@dataclass
class Character:
    id: int
    name: str
    anime: str | None
    image: str | None
    url: str | None


async def character_at(rank: int) -> Character:
    """Le perso classé `rank` (1 à 5 000) par nombre de favoris sur AniList."""
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.post(API_URL, json={"query": QUERY, "variables": {"rank": rank}}) as response:
                if response.status != 200:
                    raise AniListUnavailable(f"AniList a répondu {response.status}")
                data = await response.json()
    except (aiohttp.ClientError, asyncio.TimeoutError) as error:
        raise AniListUnavailable(str(error)) from error

    characters = ((data.get("data") or {}).get("Page") or {}).get("characters") or []

    if not characters:
        raise AniListUnavailable(f"Aucun perso au rang {rank}")

    return parse_character(characters[0])


def parse_character(raw: dict) -> Character:
    media = (raw.get("media") or {}).get("nodes") or []
    title = media[0]["title"] if media else {}

    return Character(
        id=raw["id"],
        name=(raw.get("name") or {}).get("full") or "?",
        anime=title.get("english") or title.get("romaji"),
        image=(raw.get("image") or {}).get("large"),
        url=raw.get("siteUrl"),
    )
