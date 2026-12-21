"""Raretés du gacha (shared/gacha.json, aussi affichées sur le site).

La rareté vient de la popularité sur AniList : les 50 persos les plus aimés sont mythiques,
ceux classés de 2 501 à 5 000 sont communs. On tire d'abord la rareté, puis un perso au hasard
dans sa tranche du classement.
"""
import json
import random
from dataclasses import dataclass
from pathlib import Path

GACHA_PATH = Path(__file__).resolve().parents[3] / "shared" / "gacha.json"


@dataclass(frozen=True)
class Rarity:
    key: str
    label: str
    label_en: str
    emoji: str
    stars: int
    color: int
    first_rank: int
    last_rank: int
    chance: float
    xp: int
    points: int  # valeur d'un perso de cette rareté (classement « valeur de collection »)

    def name(self, language: str) -> str:
        return self.label_en if language == "en" else self.label

    @property
    def star_text(self) -> str:
        return "★" * self.stars + "☆" * (5 - self.stars)


def _load() -> list[Rarity]:
    raw = json.loads(GACHA_PATH.read_text(encoding="utf-8"))["rarities"]

    return [
        Rarity(r["key"], r["label"], r["labelEn"], r["emoji"], r["stars"], int(r["color"].lstrip("#"), 16),
               r["ranks"][0], r["ranks"][1], r["chance"], r["xp"], r.get("points", 1))
        for r in raw
    ]


RARITIES = _load()
BY_KEY = {rarity.key: rarity for rarity in RARITIES}


def roll_rarity(rng: random.Random = random) -> Rarity:
    return rng.choices(RARITIES, weights=[rarity.chance for rarity in RARITIES])[0]


def roll_rank(rarity: Rarity, rng: random.Random = random) -> int:
    """Place au classement de popularité AniList du perso tiré (1 = le plus populaire)."""
    return rng.randint(rarity.first_rank, rarity.last_rank)


def roll_rarity_at_least(key: str, rng: random.Random = random) -> Rarity:
    """Tirage garanti : cette rareté ou mieux, avec les mêmes chances relatives."""
    allowed = RARITIES[:RARITIES.index(BY_KEY[key]) + 1]
    return rng.choices(allowed, weights=[rarity.chance for rarity in allowed])[0]
