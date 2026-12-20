import yt_dlp

from .constants import YTDL_OPTIONS
from .models import MusicTrack
from .soundcloud import full_track, is_preview
from .youtube_title import YOUTUBE_LINK, youtube_title

# Quand YouTube refuse (serveur pris pour un robot), on cherche le morceau sur SoundCloud :
# voir soundcloud.py (sans les aperçus de 30 s des morceaux Go+).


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


def _reason(error: Exception) -> str:
    """Le motif du refus, sans le préfixe « ERROR: [youtube] id: » : pour savoir quoi corriger."""
    return str(error).split(": ", 2)[-1][:120]


def _extract_with_fallback(query: str, search_text: str | None) -> dict:
    """YouTube d'abord ; en cas de refus, la même recherche sur SoundCloud."""
    try:
        return _extract(query)
    except yt_dlp.utils.DownloadError as error:
        if not search_text:
            raise

        print(f"⚠️ YouTube indisponible ({_reason(error)}) : recherche sur SoundCloud.")
        return full_track(search_text, _extract)


def search_track(query: str, requester_id: int) -> MusicTrack:
    """Recherche un morceau (texte ou lien) et prépare la piste."""
    is_link = query.startswith(("http://", "https://"))
    search_query = query if is_link else f"ytsearch1:{query}"

    try:
        info = _extract_with_fallback(search_query, None if is_link else query)
    except yt_dlp.utils.DownloadError as error:
        # Lien YouTube refusé (ex. une suggestion de /play) : on cherche son titre sur SoundCloud
        title = youtube_title(query) if is_link and YOUTUBE_LINK.search(query) else None
        if not title:
            raise
        print(f"⚠️ YouTube refuse {query} ({_reason(error)}) : recherche de « {title} » sur SoundCloud.")
        info = full_track(title, _extract)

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


def extract_stream(query: str, title: str | None = None) -> dict:
    """Le morceau prêt à jouer : ce qu'a trouvé yt-dlp, à passer à source.YtdlAudio (qui le
    télécharge sans réextraire). `title` : pour chercher sur SoundCloud si YouTube refuse."""
    info = _extract_with_fallback(query, title)

    if not info.get("url"):
        raise RuntimeError("Aucun flux audio trouvé.")
    if is_preview(info):  # morceau SoundCloud Go+ : 30 s seulement. Une version complète ailleurs ?
        if not title:
            raise RuntimeError("Seul un aperçu de 30 s est disponible pour ce morceau.")
        info = full_track(title, _extract)

    return info


def stream_duration(info: dict) -> int | None:
    duration = info.get("duration")
    return int(duration) if duration else None


def extract_stream_url(query: str, title: str | None = None) -> str:
    return extract_stream(query, title)["url"]

