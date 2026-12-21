"""python -m pytest tools/medal-watcher : le choix du passage, sans FFmpeg."""
from cutting import choose, peak_time


def test_action_at_the_end_keeps_the_last_seconds():
    assert choose(60, 20, None) == (40, 20)
    assert choose(60, 20, 55) == (40, 20)  # pic dans le passage : rien ne bouge


def test_earlier_peak_moves_the_passage_back_with_a_few_seconds_after_it():
    assert choose(60, 20, 30) == (15, 20)  # 5 s gardées après le pic
    assert choose(60, 20, 3) == (0, 20)  # jamais avant le début du clip


def test_short_clip_is_kept_whole():
    assert choose(12, 20, None) == (0, 12)


def test_only_a_clear_peak_counts():
    calm = [100.0] * 40
    assert peak_time(calm) is None
    loud = calm[:20] + [900.0] * 4 + calm[24:]
    assert peak_time(loud) == (20 + 2) * 0.25  # milieu de la seconde la plus forte
