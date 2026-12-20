"""API publique de Deezer (gratuite, sans clé) : qui chante un morceau, ses titres les plus écoutés
(feats compris) et les artistes au style proche (Kaaris → Gradur, Booba, Niska… jamais M. Pokora).
Le DJ s'en sert pour choisir ; le son lui-même est ensuite cherché sur YouTube."""
import asyncio
import time

import aiohttp

from .matching import artist_in, guess_artist

API_URL = "https://api.deezer.com"
TIMEOUT = aiohttp.ClientTimeout(total=6)
CACHE_SECONDS, CACHE_SIZE = 3600, 500

_cache: dict[str, tuple[float, dict]] = {}


class DeezerUnavailable(Exception):
    pass


async def _get(path: str, **params) -> list[dict]:
    key = f"{path}?{sorted(params.items())}"
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.get(f"{API_URL}/{path}", params=params) as response:
                body = await response.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as error:
        raise DeezerUnavailable(str(error)) from error
    if not isinstance(body, dict) or "error" in body:
        raise DeezerUnavailable(str(body)[:120])
    if len(_cache) >= CACHE_SIZE:
        del _cache[min(_cache, key=lambda k: _cache[k][0])]
    _cache[key] = (time.monotonic(), body.get("data") or [])
    return _cache[key][1]


async def find_artist(title: str, uploader: str | None) -> dict | None:
    """L'artiste du morceau, seulement s'il est bien cité dans le titre ou la chaîne YouTube :
    « Van Halen » de Kaaris ne doit pas donner le groupe Van Halen. Avec « Artiste - Titre », seul ce
    qui est avant le tiret compte (le titre de la chanson n'est pas un nom d'artiste)."""
    credited = (title.split(" - ")[0] if " - " in title else title, uploader or "")
    for track in await _get("search/track", q=title, limit=10):
        if artist_in(track["artist"]["name"], *credited):
            return track["artist"]
    guess = guess_artist(title, uploader)
    if guess:
        for artist in await _get("search/artist", q=guess, limit=5):
            if artist_in(artist["name"], *credited):
                return artist
    return None


async def top_tracks(artist_id: int, limit: int = 50) -> list[dict]:
    return await _get(f"artist/{artist_id}/top", limit=limit)


async def related_artists(artist_id: int) -> list[dict]:
    return await _get(f"artist/{artist_id}/related", limit=20)
