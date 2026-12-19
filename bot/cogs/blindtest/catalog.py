"""Thèmes « sûrs » : Disney et anime, depuis des listes écrites à la main (catalogs/*.json).

Une recherche YouTube libre (« disney français ») ramène aussi des covers, des compilations ou
d'autres langues ; ici chaque morceau est connu : son œuvre, son titre, la recherche exacte.
"""
import json
import random
from pathlib import Path

from .answers import normalize
from .song import Song

CATALOGS = Path(__file__).resolve().parent / "catalogs"
DISNEY = json.loads((CATALOGS / "disney.json").read_text(encoding="utf-8"))
ANIME = json.loads((CATALOGS / "anime.json").read_text(encoding="utf-8"))

THEME_SUGGESTIONS = {
    "fr": ["Disney (version française)", "Disney (version originale)", "Anime (openings)",
           "rap français", "rap US", "années 80", "tubes français"],
    "en": ["Disney (English)", "Disney (version française)", "Anime (openings)",
           "US rap", "French rap", "80s hits", "top hits"],
}
ANIME_WORDS = {"anime", "animes", "manga", "mangas", "opening", "openings", "otaku", "japanimation"}
FRENCH_WORDS = {"francais", "francaise", "fr", "vf", "french", "france"}
ENGLISH_WORDS = {"anglais", "anglaise", "en", "vo", "english", "original", "originale", "us", "uk"}


def catalog_songs(theme: str, server_language: str) -> list[Song] | None:
    """Les morceaux du catalogue qui correspond au thème (mélangés), ou None si aucun ne correspond."""
    words = set(normalize(theme).split())

    if "disney" in words:
        english = bool(words & ENGLISH_WORDS) or (server_language == "en" and not words & FRENCH_WORDS)
        songs = [_disney(entry, english) for entry in DISNEY]
    elif words & ANIME_WORDS:
        songs = [_anime(entry) for entry in ANIME]
    else:
        return None

    return random.sample(songs, len(songs))


def _disney(entry: dict, english: bool) -> Song:
    film, title = (entry["filmEn"], entry["en"]) if english else (entry["film"], entry["fr"])
    version = "official" if english else "version française"

    return Song(
        title=title, url=f"ytsearch1:{film} {title} Disney {version}", kind="disney", work=film,
        # On accepte aussi le nom du film et le titre dans l'autre langue
        work_aliases=(entry["film"], entry["filmEn"], *entry["filmAliases"]),
        title_aliases=(entry["fr"], entry["en"], *entry["titleAliases"]),
    )


def _anime(entry: dict) -> Song:
    return Song(
        title=entry["song"],
        url=f"ytsearch1:{entry.get('search') or entry['anime']} opening {entry['song']} {entry['artist']}",
        kind="anime", work=entry["anime"], work_aliases=tuple(entry["aliases"]),
        title_aliases=tuple(entry["songAliases"]),
    )
