"""Un morceau de blind test, et ce qu'il faut trouver pour marquer des points."""
import re
from dataclasses import dataclass, field

from .answers import BRACKETS, FEAT, _split, clean, expected_answers

# « Ninho x Jul », « Booba & Kaaris », « Gims, Vianney », « MHD feat. Tiakola » : chacun compte comme l'artiste
COLLAB = re.compile(r"\s+(?:x|&|et|and|with|avec|feat\.?|ft\.?|featuring)\s+|\s*,\s*|\s*/\s*", re.IGNORECASE)

WORK_LABELS = {"anime": "blindtest.part_anime", "disney": "blindtest.part_film", "cartoon": "blindtest.part_cartoon"}


@dataclass
class Song:
    title: str
    url: str
    duration: int | None = None
    # Catalogues (Disney, anime) : l'œuvre (film / anime) rapporte 1 point de plus que le titre
    kind: str | None = None
    work: str | None = None
    work_aliases: tuple[str, ...] = field(default_factory=tuple)
    title_aliases: tuple[str, ...] = field(default_factory=tuple)
    # Recherche par artiste (/blindtest artiste:…) : tout le monde connaît l'artiste, seul le titre compte
    artist_known: bool = False
    # Titres qu'une vidéo doit porter pour être la bonne (VF : le titre français seulement)
    match_titles: tuple[str, ...] = field(default_factory=tuple)
    # Mode paroles : (début, durée) de l'extrait, coupé juste avant la ligne à trouver, et la grille
    clip: tuple[int, float] | None = None
    puzzle: object | None = None


@dataclass
class Part:
    """Une chose à trouver dans la manche (1 point chacune)."""
    label_key: str  # clé de traduction : « le titre », « l'anime », « le film »
    shown: str  # la bonne réponse, affichée quand elle est trouvée
    answers: set[str]
    points: float = 1  # l'artiste et le titre d'un morceau valent 0,5 chacun
    # Cartoons : mot pour mot (une faute de frappe par mot tolérée) : « teen titans » n'est pas « teen titans go »
    strict: bool = False


def song_parts(song: Song) -> list[Part]:
    """Morceau d'un catalogue : l'œuvre + le titre, 0,5 point chacun (générique de cartoon : l'œuvre seule). Sinon : le titre seul (artiste accepté avec)."""
    if song.kind is None or not song.work:
        return artist_and_title(song) or [Part("blindtest.part_title", song.title, expected_answers(song.title))]

    work = {clean(name) for name in (song.work, *song.work_aliases)}
    work |= {clean(name.split(":")[0]) for name in work if ":" in name}  # « Fullmetal Alchemist: Brotherhood »
    if song.kind == "cartoon":  # générique : le nom du cartoon seulement
        return [Part(WORK_LABELS[song.kind], song.work, {answer for answer in work if answer}, strict=True)]
    title = {clean(name) for name in (song.title, *song.title_aliases)}

    return [  # 0,5 point chacun : 1 point pour le morceau entier, comme « Artiste - Morceau »
        Part(WORK_LABELS[song.kind], song.work, {answer for answer in work if answer}, points=0.5),
        Part("blindtest.part_title", song.title, {answer for answer in title if answer}, points=0.5),
    ]


def artist_and_title(song: Song) -> list[Part] | None:
    """« Artiste - Morceau » : l'artiste (un des artistes d'un featuring suffit) et le titre, 0,5 point chacun.
    None si le titre de la vidéo ne les sépare pas (le titre seul vaut alors 1 point)."""
    artist, title = _split(BRACKETS.sub("", song.title))
    if song.artist_known or not artist:
        return None
    names = {clean(name) for name in COLLAB.split(artist)} | {clean(FEAT.sub("", artist)), clean(artist)}
    names, titles = {name for name in names if name}, {clean(FEAT.sub("", title))} - {""}
    if not names or not titles:
        return None
    return [Part("blindtest.part_artist", " ".join(FEAT.sub("", artist).split()), names, points=0.5),
            Part("blindtest.part_title", " ".join(FEAT.sub("", title).split()), titles, points=0.5)]
