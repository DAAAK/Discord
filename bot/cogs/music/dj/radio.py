"""/play radio: et artiste: le DJ lancé directement sur un artiste (Deezer) plutôt que sur le son en cours."""
import asyncio
import random

from discord import app_commands

from ..models import MusicTrack
from . import deezer
from .matching import normalize
from .picker import to_music_track

FIRST_FROM = 10  # le premier son : un de ses 10 titres les plus écoutés
SUGGEST_TIMEOUT = 2.2  # s : Discord laisse 3 s à l'autocomplétion


async def find_radio_artist(name: str) -> dict | None:
    """L'artiste tapé : le nom exact s'il existe (« Kaaris »), sinon le plus connu des résultats."""
    artists = await deezer._get("search/artist", q=name, limit=5)
    exact = [artist for artist in artists if normalize(artist["name"]) == normalize(name)]
    return (exact or artists or [None])[0]


async def radio_start(name: str, requester_id: int, rng: random.Random = random) -> tuple[dict, MusicTrack] | None:
    """(artiste Deezer, premier son) ; None si l'artiste ou ses titres sont introuvables.
    Le premier son n'est pas marqué « choisi par le DJ » : il devient la référence du DJ."""
    artist = await find_radio_artist(name)
    if artist is None:
        return None
    top = await deezer.top_tracks(artist["id"], FIRST_FROM)
    own = [track for track in top if track["artist"]["id"] == artist["id"]] or top
    if not own:
        return None
    return artist, to_music_track(rng.choice(own), requester_id)


async def artist_suggestions(_interaction, current: str) -> list[app_commands.Choice[str]]:
    if len(current.strip()) < 2:
        return []
    try:
        artists = await asyncio.wait_for(deezer._get("search/artist", q=current.strip(), limit=8), SUGGEST_TIMEOUT)
    except (asyncio.TimeoutError, deezer.DeezerUnavailable):
        return []
    return [app_commands.Choice(name=artist["name"][:100], value=artist["name"][:100]) for artist in artists]
