import yt_dlp

from .constants import YTDL_OPTIONS
from .models import MusicTrack


# =========================================================
# RECHERCHE YOUTUBE
# =========================================================


def search_track(
    query: str,
    requester_id: int,
) -> MusicTrack:

    search_query = query

    if not query.startswith(("http://", "https://")):
        search_query = f"ytsearch1:{query}"

    with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:

        info = ydl.extract_info(
            search_query,
            download=False,
        )

        if "entries" in info:

            entries = [entry for entry in info["entries"] if entry is not None]

            if not entries:
                raise RuntimeError("Aucun résultat trouvé.")

            info = entries[0]

        webpage_url = info.get(
            "webpage_url",
            info.get("original_url"),
        )

        # On garde l'URL YouTube réelle si possible.
        # Cela permet de réextraire un flux frais
        # lorsque le morceau commence.
        playback_query = webpage_url if webpage_url else query

        return MusicTrack(
            query=playback_query,
            title=info.get(
                "title",
                "Titre inconnu",
            ),
            webpage_url=webpage_url,
            thumbnail=info.get("thumbnail"),
            duration=info.get("duration"),
            uploader=info.get(
                "uploader",
                "Inconnu",
            ),
            requester_id=requester_id,
        )


# =========================================================
# EXTRACTION URL AUDIO
# =========================================================


def extract_stream_url(
    query: str,
) -> str:

    with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:

        info = ydl.extract_info(
            query,
            download=False,
        )

        if "entries" in info:

            entries = [entry for entry in info["entries"] if entry is not None]

            if not entries:
                raise RuntimeError("Aucun résultat audio.")

            info = entries[0]

        stream_url = info.get("url")

        if not stream_url:
            raise RuntimeError("Aucun flux audio trouvé.")

        return stream_url
