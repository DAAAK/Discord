"""Mode « suite des paroles » (comme « N'oubliez pas les paroles ») : la musique joue quelques lignes
puis se coupe juste avant la suivante (horodatages LRCLIB) ; le premier qui écrit cette ligne EXACTE
gagne 1 point par mot caché.
"""
import random
import re
from dataclasses import dataclass, field

from discord.utils import escape_markdown

from .answers import BRACKETS, normalize

HEARD = 3  # lignes entendues (affichées en entier) avant la coupure
LINES = HEARD + 1  # + la ligne à trouver
MIN_BLANKS, MAX_BLANKS = 2, 8
MIN_START = 15.0  # secondes : pas l'intro
LEAD = 2  # secondes de musique avant la 1re ligne
CUT_EARLY = 0.4  # la musique se coupe un peu avant la ligne à trouver (on n'en entend rien)
MAX_CLIP = 30
MIN_LETTERS = 3  # « je », « tu », « a » restent affichés : ils aident sans tout donner
WORD = re.compile(r"\w+")


@dataclass
class Blank:
    line: int
    start: int
    end: int
    word: str


@dataclass
class Puzzle:
    lines: list[str]
    start: int  # début de l'extrait (secondes)
    seconds: float  # durée de l'extrait : il se coupe juste avant la dernière ligne
    blanks: list[Blank] = field(default_factory=list)
    answer: str = ""  # la ligne à trouver, en `compact` (sans les chœurs entre parenthèses)
    finder: int | None = None  # qui a écrit la ligne exacte

    @property
    def points(self) -> int:
        return len(self.blanks)


def compact(text: str) -> str:
    """Ce qui compte pour « exact » : les lettres et chiffres, sans accents ni majuscules, ponctuation
    ni espaces (« J'suis » = « jsuis » = « j suis »)."""
    return normalize(text).replace(" ", "")


def _blanks(index: int, line: str) -> list[Blank]:
    """Les mots cachés de la ligne à trouver (au plus MAX_BLANKS : les plus longs), dans l'ordre. Les
    chœurs entre parenthèses (« (Sale pute!) ») restent affichés : ils ne font pas partie de la réponse."""
    backing = [range(match.start(), match.end()) for match in BRACKETS.finditer(line)]
    words = [match for match in WORD.finditer(line) if len(normalize(match[0])) >= MIN_LETTERS
             and not match[0].isdigit() and not any(match.start() in span for span in backing)]
    kept = sorted(sorted(words, key=lambda word: -len(word[0]))[:MAX_BLANKS], key=lambda word: word.start())
    return [Blank(index, match.start(), match.end(), match[0]) for match in kept]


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
            answer = compact(BRACKETS.sub(" ", lines[HEARD]))
            return Puzzle(lines, start, round(synced[i + HEARD][0] - CUT_EARLY - start, 1), blanks, answer)
    return None


def render(puzzle: Puzzle, reveal: bool = False) -> str:
    """Les lignes, mots cachés en `_____` (une barre par lettre), en gras une fois trouvés (ou révélés)."""
    shown = []
    for index, line in enumerate(puzzle.lines):
        text, cursor = "", 0
        for blank in (blank for blank in puzzle.blanks if blank.line == index):
            hidden = f"**{blank.word}**" if reveal or puzzle.finder else f"`{'_' * len(blank.word)}`"
            text += escape_markdown(line[cursor:blank.start]) + hidden
            cursor = blank.end
        shown.append("> " + text + escape_markdown(line[cursor:]))
    return "\n".join(shown)


def is_exact(guess: str, puzzle: Puzzle) -> bool:
    """Le message est-il la ligne exacte ? (majuscules, accents, ponctuation et espaces ignorés)"""
    return bool(puzzle.answer) and compact(BRACKETS.sub(" ", guess)) == puzzle.answer
