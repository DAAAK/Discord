"""Catalogues : s'assurer que la vidéo trouvée est bien le morceau attendu.

`ytsearch1:` prend le premier résultat les yeux fermés ; selon le serveur (ou le compte des cookies),
YouTube peut classer en premier une autre chanson du même film. On regarde donc plusieurs résultats
et on garde le premier dont le titre contient le titre attendu, et aucun autre titre du catalogue."""
import asyncio
import re
from collections.abc import Iterator

import yt_dlp

from .answers import clean, normalize
from .guess import _inside
from .song import Song
from .tracks import MAX_SECONDS, NOT_A_SONG, SEARCH_OPTIONS

RESULTS = 8
MIN_SECONDS = 60  # les chansons Disney / openings sont parfois courtes (1 min 30)
MIN_SECONDS_CARTOON = 25  # un générique de dessin animé dure souvent moins d'une minute
FRENCH_THEME = re.compile(r"\b(generique|vf|french|francais|fr)\b")
# Générique de fin, pub, annonce télé, extrait d'épisode : pas le générique de début
NOT_THEME = re.compile(r"\b(fin|ending|end|credits|inter|promo|pub|annonce|samedi|dimanche|mercredi|episode|extrait)\b")
SEARCH = re.compile(r"^ytsearch\d*:")
# Pas l'enregistrement original : autre voix, autre musique, ou pas une chanson du tout
NOT_ORIGINAL = re.compile(
    r"\b(medley|mashup|reprise|cover|covers|live|remix|perform|performs|scene|trailer|teaser|bande annonce|"
    r"the first take|karaoke|instrumental|piano|reaction|nightcore|slowed|8d|fandub|all songs|toutes les chansons)\b",
)


def video_matches(video_title: str, song: Song, other_titles: set[str], exact: bool = True) -> bool:
    text = f" {normalize(video_title)} "
    wanted = {clean(name) for name in (song.match_titles or (song.title, *song.title_aliases))} - {""}

    found = any(f" {name} " in text for name in wanted) if exact else _inside(text.split(), wanted)
    if not found or NOT_A_SONG.search(video_title) or NOT_ORIGINAL.search(text):
        return False

    # « Prince Ali » attendu, mais la vidéo parle de « Je suis ton meilleur ami » : non. Le nom du film
    # est retiré d'abord (« Belle » est aussi une chanson), et seul un titre écrit en entier compte.
    for name in sorted({clean(name) for name in (song.work or "", *song.work_aliases)} - {""}, key=len, reverse=True):
        text = text.replace(f" {name} ", " ")

    allowed = {clean(name) for name in (song.title, *song.title_aliases)}
    others = {title for title in other_titles if len(title) >= 4 and not any(title in name for name in allowed)}
    return not any(f" {title} " in text for title in others)


def is_french_theme(video_title: str) -> bool:
    """Cartoons : le générique de début en français."""
    text = normalize(video_title)
    return bool(FRENCH_THEME.search(text)) and not NOT_THEME.search(text)


def pin_video(song: Song, other_titles: set[str]) -> bool:
    """Remplace la recherche par le lien de la bonne vidéo ; False si aucune ne correspond.
    Titre exact d'abord ; à défaut (anime), un titre très proche (autre romanisation du japonais)."""
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as ydl:
        info = ydl.extract_info(f"ytsearch{RESULTS}:{SEARCH.sub('', song.url)}", download=False)

    shortest = MIN_SECONDS_CARTOON if song.kind == "cartoon" else MIN_SECONDS
    entries = [entry for entry in (info or {}).get("entries") or []
               if entry and entry.get("duration") and shortest <= entry["duration"] <= MAX_SECONDS]

    if song.kind == "cartoon":  # seulement les vidéos qui se disent générique / VF (pas l'intro anglaise)
        entries = [entry for entry in entries if is_french_theme(entry.get("title") or "")]

    # Disney : titre exact seulement (« Brillante », la version espagnole, n'est pas « Brillant »)
    for exact in (True,) if song.kind == "disney" else (True, False):
        for entry in entries:
            if video_matches(entry.get("title") or "", song, other_titles, exact):
                song.url, song.duration = f"https://www.youtube.com/watch?v={entry['id']}", int(entry["duration"])
                return True

    print(f"⚠️ Blind test : aucune vidéo sûre pour « {song.title} » ({song.work}), morceau suivant.")
    return False


async def next_song(pool: Iterator[Song], other_titles: set[str]) -> Song | None:
    """Le prochain morceau du pool ; ceux des catalogues sont vérifiés (et ignorés sans bonne vidéo)."""
    for song in pool:
        if song.kind is None or not SEARCH.match(song.url):
            return song
        try:
            if await asyncio.to_thread(pin_video, song, other_titles):
                return song
        except yt_dlp.utils.DownloadError as error:
            print(f"⚠️ Blind test : recherche refusée ({song.title}) : {str(error)[:120]}")

    return None
