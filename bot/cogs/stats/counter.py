"""Compteurs d'activité en mémoire, écrits en base une fois par minute (pas une requête par message)."""
from collections import defaultdict
from datetime import datetime, timezone

FIELDS = ("messages", "voice", "joins", "leaves")


def hour_of(when: datetime | None = None) -> datetime:
    when = when or datetime.now(timezone.utc)
    return when.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


class ActivityCounter:
    def __init__(self):
        self._counts: dict[tuple[int, datetime], dict[str, int]] = defaultdict(lambda: dict.fromkeys(FIELDS, 0))

    def add(self, guild_id: int, field: str, amount: int = 1, when: datetime | None = None) -> None:
        self._counts[(guild_id, hour_of(when))][field] += amount

    def take(self) -> list[tuple[int, datetime, int, int, int, int]]:
        """Tout ce qui a été compté depuis la dernière fois (et remet à zéro)."""
        counts, self._counts = self._counts, defaultdict(lambda: dict.fromkeys(FIELDS, 0))
        return [(guild, hour, *(values[field] for field in FIELDS)) for (guild, hour), values in counts.items()]

    def put_back(self, rows: list[tuple[int, datetime, int, int, int, int]]) -> None:
        """L'écriture a échoué : on garde les compteurs pour la prochaine fois."""
        for guild, hour, *values in rows:
            for field, value in zip(FIELDS, values):
                self._counts[(guild, hour)][field] += value
