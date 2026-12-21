"""python -m pytest tools/medal-watcher : le passage gardé, sans FFmpeg."""
from pytest import approx

from cutting import last_seconds


def test_keeps_the_end_of_the_clip_where_the_action_is():
    assert last_seconds(60, 30) == (30, 30)
    assert last_seconds(60.2, 30) == (approx(30.2), 30)


def test_short_clip_is_kept_whole():
    assert last_seconds(12, 30) == (0, 12)
