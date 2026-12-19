import yt_dlp

from ..constants import YTDL_OPTIONS
from ..models import MusicTrack


def search_dj_candidates(
    seed: MusicTrack,
    requester_id: int,
) -> list[MusicTrack]:

    # On récupère plusieurs résultats afin que
    # le DJ ne choisisse pas toujours le premier.
    search_query = f"ytsearch8:{seed.uploader} {seed.title} music"

    options = YTDL_OPTIONS.copy()
    options["noplaylist"] = True

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(search_query, download=False)

    if not info:
        return []

    entries = info.get("entries") or []

    tracks: list[MusicTrack] = []

    for entry in entries:

        if entry is None:
            continue

        webpage_url = entry.get("webpage_url") or entry.get("original_url")

        video_id = entry.get("id")

        if not webpage_url and video_id:
            webpage_url = f"https://www.youtube.com/" f"watch?v={video_id}"

        if not webpage_url:
            continue

        title = entry.get("title", "Titre inconnu")

        uploader = entry.get("uploader") or entry.get("channel") or "Inconnu"

        duration = entry.get("duration")

        if duration is not None:
            try:
                duration = int(duration)
            except (TypeError, ValueError):
                duration = None

        # Évite les Shorts très courts,
        # les compilations, podcasts, mixes, etc.
        if duration is not None:

            if duration < 60:
                continue

            if duration > 900:
                continue

        thumbnail = entry.get("thumbnail")

        if not thumbnail and video_id:
            thumbnail = f"https://i.ytimg.com/vi/" f"{video_id}/hqdefault.jpg"

        tracks.append(
            MusicTrack(
                query=webpage_url,
                title=title,
                webpage_url=webpage_url,
                thumbnail=thumbnail,
                duration=duration,
                uploader=uploader,
                requester_id=requester_id,
                is_dj_track=True,
                dj_seed_title=seed.title,
            )
        )

    return tracks
