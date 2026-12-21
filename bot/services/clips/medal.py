"""Lire un clip Medal (lien partagé) : titre, durée et lien direct de la vidéo, via yt-dlp."""
import re
from dataclasses import dataclass

import yt_dlp

from .errors import ClipError

MEDAL_LINK = re.compile(r"^https?://(?:www\.)?medal\.tv/\S+$", re.IGNORECASE)
TIME = re.compile(r"^(?:(\d+):)?(?:(\d+):)?(\d+(?:[.,]\d+)?)$")
OPTIONS = {"quiet": True, "no_warnings": True, "noplaylist": True}


@dataclass
class MedalClip:
    url: str  # le lien Medal partagé
    title: str
    duration: float
    video: str  # lien direct du mp4 (temporaire) : lu par FFmpeg et par le lecteur du site
    uploader: str | None = None


def resolve(url: str) -> MedalClip:
    """Bloquant (yt-dlp) : à lancer dans un thread."""
    url = url.strip()
    if not MEDAL_LINK.match(url):
        raise ClipError("clip.bad_link")
    try:
        with yt_dlp.YoutubeDL(OPTIONS) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as error:
        print(f"⚠️ Clip Medal illisible ({url}) : {str(error)[:120]}")
        raise ClipError("clip.not_found") from None

    if not info or not info.get("url") or not info.get("duration"):
        raise ClipError("clip.not_found")
    return MedalClip(url, info.get("title") or "Clip", float(info["duration"]), info["url"], info.get("uploader"))


def parse_time(text: str | float | int) -> float:
    """« 12 », « 0:12 », « 1:05:30 », « 12,5 » → secondes."""
    if isinstance(text, (int, float)):
        seconds = float(text)
    else:
        match = TIME.match(str(text).strip())
        if not match:
            raise ClipError("clip.bad_time")
        parts = [float(part.replace(",", ".")) for part in match.groups() if part is not None]
        seconds = sum(part * 60 ** index for index, part in enumerate(reversed(parts)))
    if seconds < 0:
        raise ClipError("clip.bad_time")
    return seconds


def clock(seconds: float) -> str:
    """62.4 → « 1:02 »"""
    whole = int(seconds)
    return f"{whole // 3600}:{whole // 60 % 60:02}:{whole % 60:02}" if whole >= 3600 else f"{whole // 60}:{whole % 60:02}"
