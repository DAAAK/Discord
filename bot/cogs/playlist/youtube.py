import yt_dlp

from cogs.music.cookies import with_cookies

YTDL_PLAYLIST_OPTIONS = with_cookies({
    "quiet": True,
    "no_warnings": True,
    "extract_flat": True,
    "skip_download": True,
    "ignoreerrors": True,
})


def extract_youtube_playlist(
    url: str,
) -> tuple[str, list[dict]]:

    with yt_dlp.YoutubeDL(YTDL_PLAYLIST_OPTIONS) as ydl:
        info = ydl.extract_info(url, download=False)

    if info is None:
        raise RuntimeError("Impossible de récupérer la playlist.")

    entries = info.get("entries")

    if entries is None:
        raise RuntimeError("Cette URL ne semble pas être une playlist.")

    playlist_title = info.get(
        "title",
        "Playlist YouTube",
    )

    tracks = []

    for entry in entries:

        if entry is None:
            continue

        video_id = entry.get("id")
        title = entry.get("title")

        if not video_id or not title:
            continue

        # =============================================
        # URL YOUTUBE
        # =============================================

        url_value = entry.get("webpage_url") or entry.get("url")

        if not url_value or not str(url_value).startswith(("http://", "https://")):
            url_value = f"https://www.youtube.com/" f"watch?v={video_id}"

        # =============================================
        # THUMBNAIL
        # =============================================

        thumbnail = entry.get("thumbnail")

        # extract_flat ne fournit pas toujours
        # la miniature, donc fallback YouTube.
        if not thumbnail:
            thumbnail = f"https://i.ytimg.com/vi/" f"{video_id}/hqdefault.jpg"

        # =============================================
        # TRACK
        # =============================================

        tracks.append(
            {
                "title": title,
                "url": url_value,
                "uploader": (
                    entry.get("uploader") or entry.get("channel") or "Inconnu"
                ),
                "duration": entry.get("duration"),
                "thumbnail": thumbnail,
            }
        )

    return playlist_title, tracks
