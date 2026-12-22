"""Animes du /quiz-emoji, dans emoji_animes.json : titre affiché, autres titres acceptés (écrits exactement :
casse, accents et ponctuation ignorés) et plusieurs suites d'emojis. Pour en ajouter : une ligne de plus,
avec au moins 2 suites, chacune jamais utilisée ailleurs (vérifié par les tests)."""
import json
import random
from pathlib import Path
from typing import NamedTuple

# Un anime n'est pas reproposé tant que les 3/4 des autres ne sont pas sortis sur le serveur.
AVOID_SHARE = 3 / 4


class Anime(NamedTuple):
    title: str
    answers: tuple[str, ...]
    emojis: tuple[str, ...]


ANIMES = tuple(
    Anime(entry["title"], tuple(entry["answers"]), tuple(entry["emojis"]))
    for entry in json.loads(Path(__file__).with_name("emoji_animes.json").read_text(encoding="utf-8"))
)


def choose(history: list[tuple[str, str]], rng: random.Random | None = None) -> tuple[Anime, str]:
    """L'anime et la suite d'emojis à proposer. `history` : (titre, emojis) déjà sortis sur ce serveur,
    du plus récent au plus ancien. L'anime n'est pas parmi les derniers sortis ; ses emojis sont une suite
    jamais montrée, ou sinon celle montrée il y a le plus longtemps (jamais la même que la fois d'avant)."""
    rng = rng or random
    recent: list[str] = []
    for title, _ in history:
        if title not in recent:
            recent.append(title)
    avoid = set(recent[: int(len(ANIMES) * AVOID_SHARE)])
    anime = rng.choice([a for a in ANIMES if a.title not in avoid])

    shown = [emojis for title, emojis in history if title == anime.title and emojis in anime.emojis]
    fresh = [emojis for emojis in anime.emojis if emojis not in shown]
    return anime, rng.choice(fresh) if fresh else max(anime.emojis, key=shown.index)
