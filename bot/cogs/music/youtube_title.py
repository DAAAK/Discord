"""Titre d'une vidéo YouTube sans passer par sa page (que YouTube bloque aux serveurs pris pour des
robots) : sert à chercher le même morceau sur SoundCloud quand YouTube refuse un lien."""
import json
import re
import urllib.parse
import urllib.request

OEMBED_URL = "https://www.youtube.com/oembed"
YOUTUBE_LINK = re.compile(r"^https?://([a-z0-9-]+\.)?(youtube\.com|youtu\.be)/", re.IGNORECASE)


def youtube_title(url: str) -> str | None:
    """Titre d'une vidéo YouTube via oEmbed : pas de contrôle anti-robot, contrairement à la page."""
    try:
        request = urllib.request.Request(f"{OEMBED_URL}?{urllib.parse.urlencode({'url': url, 'format': 'json'})}",
                                         headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.load(response).get("title") or None
    except (OSError, ValueError):
        return None
