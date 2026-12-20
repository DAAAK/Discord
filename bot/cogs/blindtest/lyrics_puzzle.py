"""Mode « suite des paroles » : la musique joue quelques lignes puis se coupe ; il faut trouver la
ligne suivante (chaque mot caché = 1 point), comme dans « N'oubliez pas les paroles ».

Les paroles synchronisées (LRCLIB) disent quand chaque ligne est chantée : l'extrait s'arrête juste
avant la ligne à trouver.
"""
import random
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from discord.utils import escape_markdown

from .answers import SIMILARITY, normalize

HEARD = 3  # lignes entendues (affichées en entier) avant la coupure
LINES = HEARD + 1  # + la ligne à trouver
MIN_BLANKS, MAX_BLANKS = 2, 8
MIN_START = 15.0  # secondes : pas l'intro
LEAD = 2  # secondes de musique avant la 1re ligne
CUT_EARLY = 0.4  # la musique se coupe un peu avant la ligne à trouver (on n'en entend rien)
MAX_CLIP = 30
MIN_LETTERS = 3  # « je », « tu », « a » restent affichés : ils aident sans tout donner
TYPO_FROM = 5  # dès 5 lettres, une petite faute de frappe est acceptée
WORD = re.compile(r"\w+")


@dataclass
class Blank:
    line: int
    start: int
    end: int
    word: str
    answer: str  # normalisé : « Été » → « ete »
    finder: int | None = None


@dataclass
class Puzzle:
    lines: list[str]
    start: int  # début de l'extrait (secondes)
    seconds: float  # durée de l'extrait : il se coupe juste avant la dernière ligne
    blanks: list[Blank] = field(default_factory=list)

    def missing(self) -> list[Blank]:
        return [blank for blank in self.blanks if blank.finder is None]


def _blanks(index: int, line: str) -> list[Blank]:
    """Les mots de la ligne à trouver (au plus MAX_BLANKS : les plus longs), dans l'ordre de la ligne."""
    words = [match for match in WORD.finditer(line) if len(normalize(match[0])) >= MIN_LETTERS and not match[0].isdigit()]
    kept = sorted(sorted(words, key=lambda word: -len(word[0]))[:MAX_BLANKS], key=lambda word: word.start())
    return [Blank(index, match.start(), match.end(), match[0], normalize(match[0])) for match in kept]


def make_puzzle(synced: list[tuple[float, str]], rng: random.Random | None = None) -> Puzzle | None:
    """HEARD lignes chantées à la suite (sans pause instrumentale, après l'intro), puis la ligne à trouver."""
    rng = rng or random.Random()
    starts = [
        i for i in range(len(synced) - LINES + 1)
        if synced[i][0] >= MIN_START and all(text.strip() for _, text in synced[i:i + LINES])
        and synced[i + HEARD][0] - synced[i][0] + LEAD <= MAX_CLIP
    ]
    rng.shuffle(starts)

    for i in starts:
        lines = [text.strip() for _, text in synced[i:i + LINES]]
        blanks = _blanks(HEARD, lines[HEARD])
        if len(blanks) >= MIN_BLANKS:
            start = max(0, int(synced[i][0] - LEAD))
            return Puzzle(lines, start, round(synced[i + HEARD][0] - CUT_EARLY - start, 1), blanks)
    return None


def render(puzzle: Puzzle, reveal: bool = False) -> str:
    """Les lignes, mots cachés en `_____` (une barre par lettre), mots trouvés (ou révélés) en gras."""
    shown = []
    for index, line in enumerate(puzzle.lines):
        text, cursor = "", 0
        for blank in (blank for blank in puzzle.blanks if blank.line == index):
            hidden = f"**{blank.word}**" if reveal or blank.finder else f"`{'_' * len(blank.word)}`"
            text += escape_markdown(line[cursor:blank.start]) + hidden
            cursor = blank.end
        shown.append("> " + text + escape_markdown(line[cursor:]))
    return "\n".join(shown)


def found_blanks(guess: str, puzzle: Puzzle) -> list[Blank]:
    """Les trous encore vides que ce message remplit (plusieurs mots possibles dans un message)."""
    words = normalize(guess).split()
    return [blank for blank in puzzle.missing() if any(_same(word, blank.answer) for word in words)]


def _same(word: str, answer: str) -> bool:
    return word == answer or (len(answer) >= TYPO_FROM and SequenceMatcher(None, word, answer).ratio() >= SIMILARITY)
