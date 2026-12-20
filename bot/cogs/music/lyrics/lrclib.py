"""Paroles depuis LRCLIB (base libre et gratuite, sans clé) : synchronisées à la ligne près quand
elles existent (« [00:58.95] Bats les couilles de l'Himalaya »), sinon le texte brut."""
import asyncio
import re
import time
from dataclasses import dataclass

import aiohttp

from ..dj.matching import DECORATION, FEATURING, artist_in, clean_channel, normalize

API_URL = "https://lrclib.net/api/search"
TIMEOUT = aiohttp.ClientTimeout(total=8)
HEADERS = {"User-Agent": "discord-music-bot (lyrics)"}
MAX_GAP = 15  # secondes d'écart de durée tolérées (version clip / album)
LRC_LINE = re.compile(r"^\[(\d+):(\d+(?:\.\d+)?)\](.*)$")
CACHE_SECONDS = 3600

_cache: dict[str, tuple[float, "Lyrics | None"]] = {}


@dataclass
class Lyrics:
    synced: list[tuple[float, str]]  # (seconde, ligne), vide si pas de version synchronisée
    plain: str
    duration: float | None = None  # durée du morceau chez LRCLIB (les horodatages valent pour cette version)


def parse_lrc(text: str) -> list[tuple[float, str]]:
    lines = []
    for raw in (text or "").splitlines():
        if match := LRC_LINE.match(raw.strip()):
            lines.append((int(match[1]) * 60 + float(match[2]), match[3].strip()))
    return sorted(lines)


def search_text(title: str, uploader: str | None) -> str:
    """« KAARIS - VAN HALEN (Clip Officiel) » → « KAARIS - VAN HALEN » ; « Bizon » → « Kaaris Bizon »."""
    text = " ".join(FEATURING.sub("", DECORATION.sub(" ", title)).split())
    channel = clean_channel((uploader or "").split(",")[0])
    return text if not channel or artist_in(channel, title) else f"{channel} {text}"


def credited(result: dict, title: str, uploader: str | None) -> bool:
    """Un des artistes est cité avant le tiret (« Artiste - Titre ») ou est la chaîne : le groupe
    Van Halen ne vaut pas pour « KAARIS - VAN HALEN »."""
    names = re.split(r"\s*(?:&|,|\bfeat\.?|\bft\.?|\bx\b)\s*", result.get("artistName") or "", flags=re.IGNORECASE)
    artist_part = title.split(" - ")[0] if " - " in title else title
    return any(name and artist_in(name, artist_part, uploader or "") for name in names)


def best_match(results: list[dict], title: str, uploader: str | None, duration: int | None) -> dict | None:
    """Le bon artiste, une durée proche du morceau joué, et de préférence synchronisé."""
    usable = [
        result for result in results
        if (result.get("syncedLyrics") or result.get("plainLyrics")) and credited(result, title, uploader)
        and (not duration or abs((result.get("duration") or 0) - duration) <= MAX_GAP)
    ]
    usable.sort(key=lambda r: (not r.get("syncedLyrics"), abs((r.get("duration") or 0) - (duration or 0))))
    return usable[0] if usable else None


async def find_lyrics(title: str, uploader: str | None, duration: int | None) -> Lyrics | None:
    key = normalize(f"{title} {uploader} {duration}")
    if (hit := _cache.get(key)) and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT, headers=HEADERS) as session:
            async with session.get(API_URL, params={"q": search_text(title, uploader)}) as response:
                results = await response.json(content_type=None) if response.status == 200 else []
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
        return None  # pas mis en cache : LRCLIB peut répondre au prochain clic

    match = best_match(results if isinstance(results, list) else [], title, uploader, duration)
    lyrics = (Lyrics(parse_lrc(match.get("syncedLyrics") or ""), match.get("plainLyrics") or "", match.get("duration"))
              if match else None)
    if len(_cache) >= 300:
        _cache.clear()
    _cache[key] = (time.monotonic(), lyrics)
    return lyrics
