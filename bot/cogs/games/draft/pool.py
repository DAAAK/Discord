"""Persos du /draft : stats et rareté de départ dans shared/draft.json, corrigées, retirées ou complétées par chaque
serveur sur le site (table DraftCharacters, qui passe avant le fichier). La rareté est celle du gacha : plus un perso
est rare, moins il tombe (poids par rareté : réglages draftWeightMythic… du module games, onglet Draft du site)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

SHARED = Path(__file__).resolve().parents[4] / "shared"
DATA = json.loads((SHARED / "draft.json").read_text(encoding="utf-8"))
RARITIES = {r["key"]: r for r in json.loads((SHARED / "gacha.json").read_text(encoding="utf-8"))["rarities"]}
STATS: list[str] = [stat["key"] for stat in DATA["stats"]]
LABELS = {stat["key"]: stat for stat in DATA["stats"]}
MIN_STAT, MAX_STAT = 1, 10
DEFAULT_RARITY = "epic"  # perso sans rareté connue (ajouté à la main)


@dataclass(frozen=True)
class Fighter:
    id: int
    name: str
    anime: str | None
    image: str | None
    stats: dict[str, int] = field(default_factory=dict, compare=False, hash=False)
    rarity: str = DEFAULT_RARITY

    def stat(self, key: str) -> int:
        return int(self.stats.get(key, MIN_STAT))


def stat_label(language: str, key: str) -> str:
    """« 💪 Force » / « 💪 Strength »"""
    stat = LABELS[key]
    return f"{stat['emoji']} {stat.get(language) or stat['fr']}"


def rarity_label(language: str, key: str) -> str:
    """« 🔴 Mythique » / « 🔴 Mythic »"""
    rarity = RARITIES.get(key, RARITIES[DEFAULT_RARITY])
    return f"{rarity['emoji']} {rarity['labelEn'] if language == 'en' else rarity['label']}"


def weight_key(rarity: str) -> str:
    """mythic → draftWeightMythic (réglage du module games)"""
    return "draftWeight" + rarity.capitalize()


def _rarity(value) -> str:
    return value if value in RARITIES else DEFAULT_RARITY


def _clamped(stats: dict) -> dict[str, int]:
    return {key: max(MIN_STAT, min(MAX_STAT, int(stats.get(key, MIN_STAT)))) for key in STATS}


def default_fighters() -> dict[int, Fighter]:
    return {c["id"]: Fighter(c["id"], c["name"], c.get("anime"), c.get("image"), _clamped(c), _rarity(c.get("rarity")))
            for c in DATA["characters"]}


def merge(changes: list[dict]) -> list[Fighter]:
    """Persos de départ + changements du serveur (stats corrigées, persos ajoutés, ou retirés)."""
    fighters = default_fighters()
    for change in changes:
        if change["removed"]:
            fighters.pop(change["id"], None)
        else:
            fighters[change["id"]] = Fighter(change["id"], change["name"], change.get("anime"), change.get("image"),
                                             _clamped(change["stats"]), _rarity(change.get("rarity")))
    return list(fighters.values())


async def draft_pool(bot, guild_id: int) -> list[Fighter]:
    return merge(await bot.database.draft_characters(guild_id))


async def draft_weights(bot, guild_id: int) -> dict[str, float]:
    """Poids de tirage de chaque rareté sur ce serveur (un perso de poids 6 tombe 6 fois plus qu'un perso de poids 1)."""
    options = await bot.guild_settings.options(guild_id, "games")
    return {key: max(0.0, float(options.get(weight_key(key), 1))) for key in RARITIES}
