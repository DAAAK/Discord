"""Raretés du gacha (shared/gacha.json, aussi affichées sur le site).

La rareté vient de la popularité sur AniList : les 50 persos les plus aimés sont mythiques,
ceux classés de 2 501 à 5 000 sont communs. On tire d'abord la rareté, puis un perso au hasard
dans sa tranche du classement. Les chances de chaque rareté se règlent par serveur sur le site
(chanceMythic… du module gacha) ; par défaut, celles de shared/modules.json.
"""
import json
import random
from dataclasses import dataclass
from pathlib import Path

SHARED = Path(__file__).resolve().parents[3] / "shared"
GACHA_PATH = SHARED / "gacha.json"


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
    chance: float  # % par défaut (le site peut le changer pour un serveur)
    xp: int
    points: int  # valeur d'un perso de cette rareté (classement « valeur de collection »)

    def name(self, language: str) -> str:
        return self.label_en if language == "en" else self.label

    @property
    def star_text(self) -> str:
        return "★" * self.stars + "☆" * (5 - self.stars)


def chance_key(key: str) -> str:
    """Nom du réglage du site : chanceMythic, chanceCommon…"""
    return "chance" + key[0].upper() + key[1:]


def _load() -> list[Rarity]:
    raw = json.loads(GACHA_PATH.read_text(encoding="utf-8"))["rarities"]
    defaults = json.loads((SHARED / "modules.json").read_text(encoding="utf-8"))["options"]["gacha"]

    return [
        Rarity(r["key"], r["label"], r["labelEn"], r["emoji"], r["stars"], int(r["color"].lstrip("#"), 16),
               r["ranks"][0], r["ranks"][1], defaults[chance_key(r["key"])], r["xp"], r.get("points", 1))
        for r in raw
    ]


RARITIES = _load()
BY_KEY = {rarity.key: rarity for rarity in RARITIES}


async def guild_chances(bot, guild_id: int) -> dict[str, float]:
    """Les chances (%) de chaque rareté sur ce serveur, réglées sur le site (onglet Gacha)."""
    options = await bot.guild_settings.options(guild_id, "gacha")
    return {rarity.key: float(options.get(chance_key(rarity.key), rarity.chance)) for rarity in RARITIES}


def _weights(rarities: list[Rarity], chances: dict[str, float] | None) -> list[float]:
    return [max(0.0, (chances or {}).get(rarity.key, rarity.chance)) for rarity in rarities]


def roll_rarity(chances: dict[str, float] | None = None, rng: random.Random = random) -> Rarity:
    """`chances` : celles du serveur (guild_chances) ; sans elles, les chances par défaut."""
    weights = _weights(RARITIES, chances)
    return rng.choices(RARITIES, weights=weights)[0] if sum(weights) > 0 else RARITIES[-1]


def roll_rank(rarity: Rarity, rng: random.Random = random) -> int:
    """Place au classement de popularité AniList du perso tiré (1 = le plus populaire)."""
    return rng.randint(rarity.first_rank, rarity.last_rank)


def roll_rarity_at_least(key: str, chances: dict[str, float] | None = None, rng: random.Random = random) -> Rarity:
    """Tirage garanti : cette rareté ou mieux, avec les mêmes chances relatives (toutes à 0 : cette rareté)."""
    allowed = RARITIES[:RARITIES.index(BY_KEY[key]) + 1]
    weights = _weights(allowed, chances)
    return rng.choices(allowed, weights=weights)[0] if sum(weights) > 0 else BY_KEY[key]
