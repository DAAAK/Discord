"""Thèmes « sûrs » : Disney, anime et génériques de cartoons, depuis des listes écrites à la main (catalogs/*.json).

Une recherche YouTube libre (« disney français ») ramène aussi des covers, des compilations ou
d'autres langues ; ici chaque morceau est connu : son œuvre, son titre, la recherche exacte.
"""
import json
import random
from pathlib import Path

from .answers import clean, normalize
from .song import Song

CATALOGS = Path(__file__).resolve().parent / "catalogs"
DISNEY = json.loads((CATALOGS / "disney.json").read_text(encoding="utf-8"))
ANIME = json.loads((CATALOGS / "anime.json").read_text(encoding="utf-8"))
CARTOONS = json.loads((CATALOGS / "cartoons.json").read_text(encoding="utf-8"))
# Tous les titres connus : une vidéo qui en contient un autre que celui attendu n'est pas la bonne
ALL_TITLES = {clean(name) for entry in DISNEY for name in (entry["fr"], entry["en"], *entry["titleAliases"])} | {
    clean(name) for entry in ANIME for name in (entry["song"], *entry["songAliases"])} | {
    clean(name) for entry in CARTOONS for name in (entry["cartoon"], *entry["aliases"])}

THEME_SUGGESTIONS = {
    "fr": ["Disney (version française)", "Anime (openings)", "Cartoons (génériques FR)", "rap français", "rap US"],
    "en": ["Disney (version française)", "Anime (openings)", "Cartoons (French theme songs)", "US rap", "French rap"],
}
# Avant l'anime : « dessins animés » contient « animes »
CARTOON_WORDS = {"cartoon", "cartoons", "dessin", "dessins", "generique", "generiques", "nickelodeon", "nick"}
ANIME_WORDS = {"anime", "animes", "manga", "mangas", "opening", "openings", "otaku", "japanimation"}
FRENCH_WORDS = {"francais", "francaise", "fr", "vf", "french", "france"}
ENGLISH_WORDS = {"anglais", "anglaise", "en", "vo", "english", "original", "originale", "us", "uk"}


def catalog_songs(theme: str, server_language: str) -> list[Song] | None:
    """Les morceaux du catalogue qui correspond au thème (mélangés), ou None si aucun ne correspond."""
    words = set(normalize(theme).split())

    if "disney" in words:
        songs = [_disney(entry, _english(words, server_language)) for entry in DISNEY]
    elif words & CARTOON_WORDS:
        songs = [_cartoon(entry) for entry in CARTOONS]
    elif words & ANIME_WORDS:
        songs = [_anime(entry) for entry in ANIME]
    else:
        return None

    return random.sample(songs, len(songs))


def _english(words: set[str], server_language: str) -> bool:
    return bool(words & ENGLISH_WORDS) or (server_language == "en" and not words & FRENCH_WORDS)


def title_only(theme: str | None, server_language: str) -> bool:
    """Cartoons et Disney en français : pas de mode paroles, on trouve seulement le titre / le cartoon."""
    words = set(normalize(theme or "").split())
    return bool(words & CARTOON_WORDS) or ("disney" in words and not _english(words, server_language))


def _disney(entry: dict, english: bool) -> Song:
    film, title = (entry["filmEn"], entry["en"]) if english else (entry["film"], entry["fr"])
    version = "official" if english else "version française"
    search = entry.get("searchEn" if english else "searchFr") or f"{film} {title} Disney {version}"

    return Song(
        title=title, url=f"ytsearch1:{search}", kind="disney", work=film,
        # On accepte aussi le nom du film et le titre dans l'autre langue
        work_aliases=(entry["film"], entry["filmEn"], *entry["filmAliases"]),
        title_aliases=(entry["fr"], entry["en"], *entry["titleAliases"]),
        match_titles=(title, *_same_language(entry["titleAliases"], entry["fr"] if english else entry["en"])),
    )


def _same_language(aliases: list[str], other_title: str) -> list[str]:
    """Les alias qui ne sont pas le titre de l'autre version (« I Won't Say » pour la VF : non)."""
    other = clean(other_title)
    return [alias for alias in aliases if clean(alias) not in other and other not in clean(alias)]


def _anime(entry: dict) -> Song:
    return Song(
        title=entry["song"],
        url=f"ytsearch1:{entry.get('search') or entry['anime']} opening {entry['song']} {entry['artist']}",
        kind="anime", work=entry["anime"], work_aliases=tuple(entry["aliases"]),
        title_aliases=tuple(entry["songAliases"]),
    )


def _cartoon(entry: dict) -> Song:
    """Générique français d'un cartoon : seul le nom du cartoon est à trouver. `url` : la vidéo VF choisie à
    la main (jouée telle quelle) ; sans elle, recherche YouTube vérifiée (titre « générique » / « VF »)."""
    names = (entry["cartoon"], *entry["aliases"])
    search = f"ytsearch1:{entry.get('search') or entry['cartoon']} générique français"
    return Song(title="Générique", url=entry.get("url") or search,
                kind="cartoon", work=entry["cartoon"], work_aliases=tuple(entry["aliases"]), match_titles=names)
