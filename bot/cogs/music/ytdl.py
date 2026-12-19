import yt_dlp

from .constants import YTDL_OPTIONS
from .models import MusicTrack

# Quand YouTube refuse (serveur pris pour un robot), on cherche le morceau sur SoundCloud.
FALLBACK_SEARCH = "scsearch1"


def _first_entry(info: dict | None) -> dict:
    if info and "entries" in info:
        entries = [entry for entry in info["entries"] if entry is not None]
        info = entries[0] if entries else None

    if not info:
        raise RuntimeError("Aucun résultat trouvé.")

    return info


def _extract(query: str) -> dict:
    with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:
        return _first_entry(ydl.extract_info(query, download=False))


def _extract_with_fallback(query: str, search_text: str | None) -> dict:
    """YouTube d'abord ; en cas de refus, la même recherche sur SoundCloud."""
    try:
        return _extract(query)
    except yt_dlp.utils.DownloadError as error:
        if not search_text:
            raise

        print(f"⚠️ YouTube indisponible ({str(error)[:80]}…) : recherche sur SoundCloud.")
        return _extract(f"{FALLBACK_SEARCH}:{search_text}")


def search_track(query: str, requester_id: int) -> MusicTrack:
    """Recherche un morceau (texte ou lien) et prépare la piste."""
    is_link = query.startswith(("http://", "https://"))
    search_query = query if is_link else f"ytsearch1:{query}"

    # Un lien YouTube refusé ne peut pas être cherché ailleurs (on ne connaît pas son titre).
    info = _extract_with_fallback(search_query, None if is_link else query)

    webpage_url = info.get("webpage_url", info.get("original_url"))

    # On garde l'URL réelle si possible : un flux frais est réextrait quand le morceau commence.
    return MusicTrack(
        query=webpage_url or query,
        title=info.get("title", "Titre inconnu"),
        webpage_url=webpage_url,
        thumbnail=info.get("thumbnail"),
        duration=info.get("duration"),
        uploader=info.get("uploader", "Inconnu"),
        requester_id=requester_id,
    )


def extract_stream(query: str, title: str | None = None) -> tuple[str, dict[str, str]]:
    """URL du flux audio + les en-têtes HTTP avec lesquels yt-dlp l'a obtenue (sans eux, YouTube
    répond souvent 403 à FFmpeg). `title` : pour chercher sur SoundCloud si YouTube refuse."""
    return extract_stream_details(query, title)[:2]


def extract_stream_details(query: str, title: str | None = None) -> tuple[str, dict[str, str], int | None]:
    """Comme extract_stream, avec la durée du morceau en secondes (si connue)."""
    info = _extract_with_fallback(query, title)
    stream_url = info.get("url")

    if not stream_url:
        raise RuntimeError("Aucun flux audio trouvé.")

    duration = info.get("duration")
    return stream_url, dict(info.get("http_headers") or {}), int(duration) if duration else None


def extract_stream_url(query: str, title: str | None = None) -> str:
    return extract_stream(query, title)[0]

