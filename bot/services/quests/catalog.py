"""Les quêtes possibles (shared/quests.json, modifiable à la main), et celles du jour et de la semaine sur un serveur.

Tout le serveur a les mêmes quêtes (tirées au hasard, mais toujours les mêmes pour ce serveur et ce jour) ;
chaque membre avance de son côté. Les jours et les semaines suivent l'heure de Paris (nouvelle semaine le lundi).
Une quête n'est proposée que si son module est actif sur le serveur.
"""
import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

QUESTS_PATH = Path(__file__).resolve().parents[3] / "shared" / "quests.json"
TIMEZONE = ZoneInfo("Europe/Paris")
PER_PERIOD = 3  # quêtes du jour, et quêtes de la semaine
# Ce que le bot sait compter (services.quests.track(…, action) dans le code) : une quête du JSON en choisit une
ACTIONS = {"messages", "voice", "quiz", "games", "blindtest", "casino", "roll", "card", "epic", "daily", "wheel",
           "fusion", "trade", "draft", "draft_win", "anime_tier"}


@dataclass(frozen=True)
class Quest:
    key: str
    action: str  # ce qui la fait avancer (ACTIONS)
    emoji: str
    module: str | None  # module nécessaire (None : toujours possible)
    daily: int  # objectif en quête du jour (0 : jamais du jour)
    weekly: int  # objectif en quête de la semaine
    text: dict  # {"fr": "Envoie {target} messages", "en": …}


def load(path: Path = QUESTS_PATH) -> list[Quest]:
    """Lit et vérifie le JSON : une erreur dedans se voit dès le démarrage, avec la quête fautive."""
    quests, seen = [], set()
    for raw in json.loads(path.read_text(encoding="utf-8"))["quests"]:
        quest = Quest(raw["key"], raw["action"], raw.get("emoji", "🎯"), raw.get("module"), int(raw.get("daily", 0)),
                      int(raw.get("weekly", 0)), raw["text"])
        problem = ("clé en double" if quest.key in seen else f"action inconnue « {quest.action} »"
                   if quest.action not in ACTIONS else "texte fr ou en manquant" if not {"fr", "en"} <= set(quest.text)
                   else "objectifs négatifs" if min(quest.daily, quest.weekly) < 0 else None)
        if problem:
            raise ValueError(f"shared/quests.json, quête « {quest.key} » : {problem}")
        seen.add(quest.key)
        quests.append(quest)
    return quests


QUESTS = load()
MODULES = {quest.module for quest in QUESTS if quest.module}


@dataclass(frozen=True)
class Period:
    scope: str  # daily, weekly
    key: str  # d:2026-12-23, w:2026-W52
    ends: datetime


def periods(now: datetime | None = None) -> tuple[Period, Period]:
    """Le jour et la semaine en cours, avec l'heure où ils finissent."""
    now = (now or datetime.now(TIMEZONE)).astimezone(TIMEZONE)
    midnight = datetime(now.year, now.month, now.day, tzinfo=TIMEZONE)
    year, week, _ = now.isocalendar()
    return (Period("daily", f"d:{now.date().isoformat()}", midnight + timedelta(days=1)),
            Period("weekly", f"w:{year}-W{week:02d}", midnight + timedelta(days=7 - now.weekday())))


def target(quest: Quest, scope: str) -> int:
    return quest.daily if scope == "daily" else quest.weekly


def pick(guild_id: int, period: Period, enabled: set[str]) -> list[Quest]:
    """Les quêtes de cette période sur ce serveur (`enabled` : ses modules actifs), d'actions toutes différentes."""
    pool = [quest for quest in QUESTS if target(quest, period.scope) and (quest.module is None or quest.module in enabled)]
    random.Random(f"{guild_id}:{period.key}").shuffle(pool)
    chosen, actions = [], set()
    for quest in pool:  # jamais deux quêtes qui comptent la même chose
        if quest.action not in actions and len(chosen) < PER_PERIOD:
            chosen.append(quest)
            actions.add(quest.action)
    return chosen
