"""Sorts de Dofus (data/dofus_spells.json : nom, classe, description, depuis DofusDB) et de Wakfu
(data/wakfu_spells.json : classe et icône seulement, les noms français n'étant pas publiés)."""
import json
import random
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from cogs.blindtest.answers import normalize

DATA = Path(__file__).with_name("data")
ICONS = {"dofus": "https://api.dofusdb.fr/img/spells/sort_{}.png",
         "wakfu": "https://static.ankama.com/wakfu/portal/game/spell/{}.png"}
RECENT = 60  # sorts récents évités, par serveur


@dataclass(frozen=True)
class Spell:
    game: str
    names: dict  # {"fr": …, "en": …} ; Wakfu : en seulement
    classes: dict  # {"fr": "Crâ", "en": "Cra"}
    description: dict  # Dofus seulement
    icon: int

    @property
    def icon_url(self) -> str:
        return ICONS[self.game].format(self.icon)

    def name(self, language: str) -> str:
        return self.names.get(language) or self.names.get("fr") or self.names["en"]

    def class_name(self, language: str) -> str:
        return self.classes.get(language) or self.classes["fr"]

    def answers(self, find: str) -> set[str]:
        """Réponses acceptées, dans les deux langues : le nom exact du sort, ou le nom de la classe."""
        values = self.names.values() if find == "spell" else self.classes.values()
        return {normalize(value) for value in values if value}

    def hint(self, language: str, find: str) -> str | None:
        """La description (Dofus), sans le nom de la classe quand c'est elle qu'il faut trouver."""
        text = self.description.get(language) or self.description.get("fr")
        if not text:
            return None
        if find == "class":
            for name in self.classes.values():
                text = re.sub(re.escape(name), "▢▢▢", text, flags=re.I)
        return text[:600]


def _load(game: str) -> tuple[Spell, ...]:
    raw = json.loads((DATA / f"{game}_spells.json").read_text(encoding="utf-8"))
    return tuple(Spell(game, entry["name"], entry["class"], entry.get("description", {}), entry["icon"]) for entry in raw)


SPELLS = {"dofus": _load("dofus"), "wakfu": _load("wakfu")}
_recent: dict[tuple[int, str], deque] = defaultdict(lambda: deque(maxlen=RECENT))


def pick_spell(guild_id: int, game: str) -> Spell:
    """Un sort au hasard, pas parmi les derniers sortis sur ce serveur."""
    recent = _recent[(guild_id, game)]
    spell = random.choice([s for s in SPELLS[game] if s.icon not in recent] or SPELLS[game])
    recent.append(spell.icon)
    return spell
