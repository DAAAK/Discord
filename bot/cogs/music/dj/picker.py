"""Choix du DJ, strict : un titre de l'artiste de référence (ou un feat où il apparaît), sinon d'un
artiste au style vraiment proche (« artistes similaires » de Deezer). Jamais n'importe quoi d'autre."""
import random

from ..models import MusicTrack
from . import deezer
from .matching import same_song, song_key

SAME_ARTIST_SHARE = 0.6  # 60 % de l'artiste lui-même (et ses feats), 40 % d'artistes proches
RELATED_ARTISTS = 6  # seulement les plus proches
POPULAR = 25  # parmi ses titres les plus écoutés
RECENT = 5  # artiste verrouillé, tout déjà joué : seulement ces derniers sont évités


def track_key(track: dict) -> str:
    return song_key(f"{track['artist']['name']} - {track['title']}")


def usable(tracks: list[dict], avoid: list[str]) -> list[dict]:
    """Ni déjà joué, ni en file, ni le morceau de référence ; un seul exemplaire de chaque titre."""
    chosen, seen = [], []
    for track in tracks:
        key, title = track_key(track), song_key(track["title"])
        if not title or any(same_song(title, other) or same_song(key, other) for other in avoid + seen):
            continue
        seen.append(key)
        chosen.append(track)
    return chosen


def to_music_track(track: dict, requester_id: int, seed_title: str | None = None) -> MusicTrack:
    """Un titre Deezer → morceau cherché sur YouTube. Avec `seed_title` : choisi par le DJ."""
    names = [artist["name"] for artist in track.get("contributors") or []] or [track["artist"]["name"]]
    title = f"{track['artist']['name']} - {track['title']}"
    album = track.get("album") or {}
    return MusicTrack(query=f"ytsearch1:{title}", title=title, webpage_url=None, uploader=", ".join(names),
                      thumbnail=album.get("cover_xl") or album.get("cover_big"), duration=track.get("duration"),
                      requester_id=requester_id, is_dj_track=seed_title is not None, dj_seed_title=seed_title)


async def pick_artist_track(artist: dict, seed: MusicTrack, avoid: list[str], requester_id: int,
                            rng: random.Random = random) -> MusicTrack | None:
    """« /play artiste: » : uniquement ses titres (feats compris). Tous déjà joués : on en rejoue,
    en évitant seulement les derniers."""
    top = await deezer.top_tracks(artist["id"])
    pool = usable(top, avoid) or usable(top, avoid[-RECENT:]) or usable(top, [])
    return to_music_track(rng.choice(pool), requester_id, seed.title) if pool else None


async def pick_dj_track(seed: MusicTrack, avoid: list[str], requester_id: int,
                        rng: random.Random = random, artist: dict | None = None) -> MusicTrack | None:
    """None si l'artiste de référence est introuvable (le DJ ne devine pas au hasard).
    `avoid` : clés (song_key) des morceaux déjà joués ou en file. `artist` : artiste verrouillé."""
    avoid = avoid + [song_key(seed.title)]
    if artist is not None:
        return await pick_artist_track(artist, seed, avoid, requester_id, rng)

    artist = await deezer.find_artist(seed.title, seed.uploader)
    if artist is None:
        return None

    sources = ["artist", "related"] if rng.random() < SAME_ARTIST_SHARE else ["related", "artist"]
    for source in sources:
        if source == "artist":
            pool = usable(await deezer.top_tracks(artist["id"]), avoid)[:POPULAR]
        else:
            pool = []
            related = (await deezer.related_artists(artist["id"]))[:RELATED_ARTISTS]
            for other in rng.sample(related, len(related)):
                pool = usable(await deezer.top_tracks(other["id"], POPULAR), avoid)
                if pool:
                    break
        if pool:
            return to_music_track(rng.choice(pool), requester_id, seed.title)
    return None
