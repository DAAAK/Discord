"""Personnages d'anime depuis l'API publique AniList (gratuite, sans clé, 30 requêtes / minute).

AniList ne laisse parcourir que les 5 000 premiers résultats d'un classement : le gacha tire
donc parmi les 5 000 persos les plus populaires (plus que de quoi remplir une collection).
"""
import asyncio
from dataclasses import dataclass

import aiohttp

from .franchises import franchise

API_URL = "https://graphql.anilist.co"
TIMEOUT = aiohttp.ClientTimeout(total=10)
# Les œuvres du perso, de la plus populaire à la moins populaire, avec son rôle dans chacune
MEDIA = "media(perPage: 10, sort: POPULARITY_DESC) { edges { characterRole node { %s } } }"
TITLE = "title { romaji english }"
QUERY = """
query ($rank: Int) {
  Page(page: $rank, perPage: 1) {
    characters(sort: FAVOURITES_DESC) {
      id name { full } image { large } siteUrl
      %s
    }
  }
}
""" % (MEDIA % TITLE)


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


def main_media(raw: dict) -> dict | None:
    """L'œuvre du perso : la plus populaire où il n'est pas un simple figurant (rôle BACKGROUND : caméo,
    comme Saiki dans Assassination Classroom), sinon la plus populaire tout court."""
    edges = [edge for edge in (raw.get("media") or {}).get("edges") or [] if edge.get("node")]
    edge = next((edge for edge in edges if edge.get("characterRole") != "BACKGROUND"), edges[0] if edges else None)
    return edge["node"] if edge else None


def parse_character(raw: dict) -> Character:
    title = (main_media(raw) or {}).get("title") or {}

    return Character(
        id=raw["id"],
        name=(raw.get("name") or {}).get("full") or "?",
        anime=franchise(title.get("english") or title.get("romaji")),
        image=(raw.get("image") or {}).get("large"),
        url=raw.get("siteUrl"),
    )
