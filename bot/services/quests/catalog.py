"""Les quêtes possibles, et celles du jour et de la semaine sur un serveur.

Tout le serveur a les mêmes quêtes (tirées au hasard, mais toujours les mêmes pour ce serveur et ce jour) ;
chaque membre avance de son côté. Les jours et les semaines suivent l'heure de Paris (nouvelle semaine le lundi).
Une quête n'est proposée que si son module est actif sur le serveur.
"""
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Europe/Paris")
PER_PERIOD = 3  # quêtes du jour, et quêtes de la semaine


@dataclass(frozen=True)
class Quest:
    key: str
    emoji: str
    module: str | None  # module nécessaire (None : toujours possible)
    daily: int  # objectif en quête du jour (0 : jamais du jour)
    weekly: int  # objectif en quête de la semaine


QUESTS = [
    Quest("messages", "💬", None, 30, 250),
    Quest("voice", "🎙️", None, 30, 240),  # minutes en vocal
    Quest("quiz", "🧠", "games", 2, 12),  # quiz perso, emoji, anagramme, devine le sort
    Quest("games", "🎮", "games", 2, 10),  # pierre-feuille-ciseaux, pendu
    Quest("blindtest", "🎵", "games", 3, 15),  # bonnes réponses au blind test
    Quest("casino", "🎰", "economy", 3, 20),  # parties avec mise
    Quest("roll", "🎴", "gacha", 5, 30),
    Quest("card", "✨", "gacha", 1, 5),  # nouveaux persos (claim, tirage payé, fusion…)
    Quest("epic", "🟣", "gacha", 0, 1),  # un perso Épique ou mieux
    Quest("daily", "📅", "economy", 1, 5),
    Quest("wheel", "🎡", "economy", 1, 5),
    Quest("fusion", "🔥", "gacha", 0, 1),
    Quest("trade", "🤝", "gacha", 0, 1),
]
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
    """Les quêtes de cette période sur ce serveur (`enabled` : ses modules actifs)."""
    pool = [quest for quest in QUESTS if target(quest, period.scope) and (quest.module is None or quest.module in enabled)]
    return random.Random(f"{guild_id}:{period.key}").sample(pool, min(PER_PERIOD, len(pool)))
