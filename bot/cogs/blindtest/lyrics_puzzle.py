"""Mode « paroles à trous » : quelques lignes du morceau, un mot caché par ligne.

Les paroles synchronisées (LRCLIB) disent quand chaque ligne est chantée : l'extrait joué est
exactement celui de ces lignes, et les joueurs écrivent les mots cachés qu'ils entendent.
"""
import math
import random
import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from discord.utils import escape_markdown

from .answers import SIMILARITY, normalize

LINES = 4  # lignes affichées (et chantées pendant l'extrait)
MIN_BLANKS = 2
MIN_START = 15.0  # secondes : pas l'intro
LEAD, TAIL = 2, 2  # secondes de musique avant la 1re ligne et après la dernière
MAX_CLIP = 30
MIN_LETTERS = 4  # un mot caché a au moins 4 lettres
TYPO_FROM = 5  # dès 5 lettres, une petite faute de frappe est acceptée
WORD = re.compile(r"\w+")
COMMON = {"dans", "pour", "avec", "mais", "tout", "plus", "comme", "elle", "nous", "vous", "suis", "fait", "quand",
          "that", "with", "your", "this", "what", "when", "yeah", "have", "just", "like", "from", "they", "there"}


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
    seconds: int  # durée de l'extrait
    blanks: list[Blank] = field(default_factory=list)

    def missing(self) -> list[Blank]:
        return [blank for blank in self.blanks if blank.finder is None]


def _blank(index: int, line: str, rng: random.Random) -> Blank | None:
    words = [match for match in WORD.finditer(line)
             if len(normalize(match[0])) >= MIN_LETTERS and normalize(match[0]) not in COMMON and not match[0].isdigit()]
    if not words:
        return None
    match = rng.choice(sorted(words, key=lambda word: -len(word[0]))[:3])  # un des plus longs mots
    return Blank(index, match.start(), match.end(), match[0], normalize(match[0]))


def make_puzzle(synced: list[tuple[float, str]], rng: random.Random | None = None) -> Puzzle | None:
    """LINES lignes chantées à la suite (sans pause instrumentale), après l'intro, avec leurs trous."""
    rng = rng or random.Random()
    starts = []
    for i in range(len(synced) - LINES + 1):
        block = synced[i:i + LINES]
        end = synced[i + LINES][0] if i + LINES < len(synced) else block[-1][0] + 4
        if block[0][0] >= MIN_START and all(text.strip() for _, text in block) and end - block[0][0] <= MAX_CLIP - LEAD - TAIL:
            starts.append((i, end))
    rng.shuffle(starts)

    for i, end in starts:
        lines = [text.strip() for _, text in synced[i:i + LINES]]
        blanks = [blank for index, line in enumerate(lines) if (blank := _blank(index, line, rng))]
        if len(blanks) >= MIN_BLANKS:
            start = max(0, int(synced[i][0] - LEAD))
            return Puzzle(lines, start, min(MAX_CLIP, math.ceil(end + TAIL - start)), blanks)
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
