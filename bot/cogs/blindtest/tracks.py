"""Les morceaux d'une partie : une playlist du serveur, ou une recherche par thème."""
import asyncio
import random
import re
from dataclasses import dataclass

import yt_dlp

from cogs.music.cookies import with_cookies

SEARCH_OPTIONS = with_cookies({"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True})
CANDIDATES = 30
MIN_SECONDS, MAX_SECONDS = 90, 480  # ni extraits trop courts, ni compilations d'une heure
# Compilations, radios en direct, playlists : pas un morceau qu'on peut deviner
NOT_A_SONG = re.compile(
    r"\b(mix|mixtape|playlist|compilation|best of|top \d+|hits 20\d\d|24/7|live radio|radio|full album|nonstop)\b",
    re.IGNORECASE,
)


@dataclass
class Song:
    title: str
    url: str
    duration: int | None = None


def _search(theme: str) -> list[Song]:
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as ydl:
        try:
            info = ydl.extract_info(f"ytsearch{CANDIDATES}:{theme}", download=False)
        except yt_dlp.utils.DownloadError:
            info = ydl.extract_info(f"scsearch{CANDIDATES}:{theme}", download=False)

    songs = []

    for entry in (info or {}).get("entries") or []:
        url = entry and (entry.get("webpage_url") or entry.get("url"))
        duration = entry.get("duration") if entry else None

        # Sans durée : souvent un direct. Hors limites : extrait ou compilation.
        if not url or not entry.get("title") or not duration or not MIN_SECONDS <= duration <= MAX_SECONDS:
            continue

        if NOT_A_SONG.search(entry["title"]):
            continue

        if not str(url).startswith("http"):
            url = f"https://www.youtube.com/watch?v={entry.get('id')}"

        songs.append(Song(entry["title"], url, int(duration) if duration else None))

    return songs


async def songs_from_theme(theme: str, suffix: str) -> list[Song]:
    """Tous les morceaux trouvés, mélangés (les premiers sont joués, les autres servent de remplaçants).
    `suffix` (« clip officiel ») oriente la recherche vers de vrais morceaux."""
    songs = await asyncio.to_thread(_search, f"{theme} {suffix}")

    return random.sample(songs, len(songs))


async def songs_from_playlist(database, guild_id: int, name: str) -> list[Song] | None:
    """Toute la playlist, mélangée ; None si elle n'existe pas sur ce serveur."""
    playlist = await database.get_guild_playlist(guild_id, name)

    if playlist is None:
        return None

    rows = await database.get_playlist_tracks(playlist["id"])
    songs = [Song(row["title"], row["url"], row["duration"]) for row in rows]

    return random.sample(songs, len(songs))


def clip_start(duration: int | None) -> int:
    """Début de l'extrait : après l'intro si le morceau est assez long."""
    if not duration or duration < 75:
        return 0

    return random.randint(25, min(70, duration - 30))
