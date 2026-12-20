# =========================================================
# YT-DLP
# =========================================================

from .cookies import with_cookies

YTDL_OPTIONS = with_cookies({
    "format": "bestaudio/best",
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "default_search": "ytsearch",
    "source_address": "0.0.0.0",
})


# =========================================================
# FFMPEG
# =========================================================

# FFmpeg lit ce que yt-dlp télécharge (voir source.py) : plus d'options HTTP côté entrée.
FFMPEG_OPTIONS = {
    "options": "-vn",
}
