"""SoundCloud en secours de YouTube, sans les aperçus de 30 s.

Les morceaux réservés aux abonnés SoundCloud Go+ ne donnent qu'un aperçu de 30 s. yt-dlp le prend
quand même (format « …_preview ») tout en annonçant la durée complète : le morceau s'arrête à 30 s.
On cherche donc plusieurs résultats et on garde le premier écoutable en entier.
"""
import re
from collections.abc import Callable

import yt_dlp

from .constants import YTDL_OPTIONS

RESULTS = 5
SEARCH_OPTIONS = {**YTDL_OPTIONS, "extract_flat": True}
# « (Clip Officiel) », « [Official Video] »… : écrit sur YouTube, jamais sur SoundCloud, et ça fausse
# la recherche. Tout ce qui est entre parenthèses / crochets, et ce qui suit un « | », est retiré.
EXTRAS = re.compile(r"\([^)]*\)|\[[^\]]*\]|【[^】]*】|\s[|｜].*$")


def search_text(title: str) -> str:
    """Le titre YouTube sans ses mentions de vidéo (« Clip Officiel »…), pour chercher sur SoundCloud."""
    return " ".join(EXTRAS.sub(" ", title).split()) or title


def is_preview(info: dict) -> bool:
    """yt-dlp n'a trouvé que l'aperçu de 30 s (morceau SoundCloud Go+)."""
    formats = [info, *(info.get("requested_formats") or [])]
    return any("preview" in str(item.get("format_id") or "") for item in formats)


def search_urls(text: str) -> list[str]:
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as ydl:
        info = ydl.extract_info(f"scsearch{RESULTS}:{text}", download=False)

    entries = [entry for entry in (info or {}).get("entries") or [] if entry]
    return [url for entry in entries if (url := entry.get("url") or entry.get("webpage_url"))]


def full_track(text: str, extract: Callable[[str], dict]) -> dict:
    """Le premier résultat SoundCloud écoutable en entier (pas un aperçu de 30 s)."""
    for url in search_urls(search_text(text)):
        try:
            info = extract(url)
        except yt_dlp.utils.DownloadError:
            continue

        if not is_preview(info):
            return info

    raise RuntimeError(f"Pas de version complète sur SoundCloud pour « {text[:80]} ».")
