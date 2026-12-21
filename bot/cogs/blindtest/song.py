"""Un morceau de blind test, et ce qu'il faut trouver pour marquer des points."""
from dataclasses import dataclass, field

from .answers import clean, expected_answers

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
    # Cartoons : mot pour mot (une faute de frappe par mot tolérée) : « teen titans » n'est pas « teen titans go »
    strict: bool = False


def song_parts(song: Song) -> list[Part]:
    """Morceau d'un catalogue : l'œuvre + le titre (générique de cartoon : l'œuvre seule). Sinon : le titre seul (artiste accepté avec)."""
    if song.kind is None or not song.work:
        return [Part("blindtest.part_title", song.title, expected_answers(song.title))]

    work = {clean(name) for name in (song.work, *song.work_aliases)}
    work |= {clean(name.split(":")[0]) for name in work if ":" in name}  # « Fullmetal Alchemist: Brotherhood »
    if song.kind == "cartoon":  # générique : le nom du cartoon seulement
        return [Part(WORK_LABELS[song.kind], song.work, {answer for answer in work if answer}, strict=True)]
    title = {clean(name) for name in (song.title, *song.title_aliases)}

    return [
        Part(WORK_LABELS[song.kind], song.work, {answer for answer in work if answer}),
        Part("blindtest.part_title", song.title, {answer for answer in title if answer}),
    ]
