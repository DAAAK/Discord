from database.repositories.xp.rank import XPRankRepository
from database.repositories.xp.writes import compute_level


def test_compute_level_thresholds():
    # niveau n atteint à n² × 10 XP
    assert compute_level(0) == 0
    assert compute_level(9) == 0
    assert compute_level(10) == 1
    assert compute_level(39) == 1
    assert compute_level(40) == 2
    assert compute_level(1000) == 10


def test_xp_stats_progress_inside_level():
    level, current, needed, remaining = XPRankRepository.get_xp_stats(50, 2)
    assert (level, current, needed, remaining) == (2, 10, 50, 40)


def test_xp_stats_never_negative():
    _, current, _, remaining = XPRankRepository.get_xp_stats(0, 3)
    assert current == 0 and remaining >= 0
