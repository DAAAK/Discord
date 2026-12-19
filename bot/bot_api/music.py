import asyncio

import yt_dlp
from aiohttp import web

from cogs.music.cookies import with_cookies
from cogs.playlist.youtube import extract_youtube_playlist

routes = web.RouteTableDef()

SEARCH_OPTIONS = with_cookies({"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True})
RESULTS = 6


def _track(entry: dict) -> dict | None:
    url = entry.get("webpage_url") or entry.get("url")

    if not url or not entry.get("title"):
        return None

    if not str(url).startswith(("http://", "https://")):
        url = f"https://www.youtube.com/watch?v={entry.get('id')}"

    thumbnails = entry.get("thumbnails") or [{}]

    return {
        "title": entry["title"],
        "url": url,
        "uploader": entry.get("uploader") or entry.get("channel") or "Inconnu",
        "duration": int(entry["duration"]) if entry.get("duration") else None,
        "thumbnail": entry.get("thumbnail") or thumbnails[-1].get("url"),
    }


def _search(query: str) -> list[dict]:
    """Recherche YouTube ; si YouTube refuse le serveur, la même recherche sur SoundCloud."""
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as ydl:
        try:
            info = ydl.extract_info(f"ytsearch{RESULTS}:{query}", download=False)
        except yt_dlp.utils.DownloadError:
            info = ydl.extract_info(f"scsearch{RESULTS}:{query}", download=False)

    tracks = [_track(entry) for entry in (info or {}).get("entries") or [] if entry]

    return [track for track in tracks if track]


@routes.get("/music/search")
async def search(request: web.Request) -> web.Response:
    query = request.query.get("q", "").strip()[:200]

    if not query:
        raise ValueError("Recherche vide")

    if query.startswith(("http://", "https://")):
        raise ValueError("Pour un lien, utilise l'import de playlist ou cherche le titre")

    tracks = await asyncio.get_running_loop().run_in_executor(None, _search, query)
    return web.json_response({"tracks": tracks})


@routes.get("/music/playlist")
async def playlist(request: web.Request) -> web.Response:
    """Titres d'une playlist YouTube, pour l'importer depuis le site."""
    url = request.query.get("url", "").strip()

    if not url.startswith(("http://", "https://")):
        raise ValueError("Lien de playlist invalide")

    try:
        title, tracks = await asyncio.get_running_loop().run_in_executor(None, extract_youtube_playlist, url)
    except (RuntimeError, yt_dlp.utils.DownloadError) as error:
        raise ValueError(str(error)[:200]) from None

    return web.json_response({"title": title, "tracks": tracks[:500]})
