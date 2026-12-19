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

FFMPEG_OPTIONS = {
    "before_options": (
        "-reconnect 1 " "-reconnect_streamed 1 " "-reconnect_delay_max 5"
    ),
    "options": "-vn",
}
