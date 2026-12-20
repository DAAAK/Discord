import asyncio
import random

from cogs.blindtest import clips
from cogs.blindtest.lyrics_puzzle import found_blanks, make_puzzle, render
from cogs.blindtest.song import Song

SYNCED = [
    (2.0, "Intro parlée qui ne compte pas"),
    (20.0, "Je marche seul dans la ville endormie"),
    (24.5, "Les lumières dansent sous la pluie"),
    (29.0, "Personne ne connaît mon histoire"),
    (33.0, "Je chante encore jusqu'au matin"),
    (37.5, ""),  # pause instrumentale
    (50.0, "Refrain"),
]


def test_puzzle_takes_four_sung_lines_after_the_intro_with_one_blank_each():
    puzzle = make_puzzle(SYNCED, random.Random(1))
    assert puzzle.lines[0] == "Je marche seul dans la ville endormie" and len(puzzle.lines) == 4
    assert puzzle.start == 18 and puzzle.seconds == 22  # 2 s avant la 1re ligne → 2 s après la dernière
    assert len(puzzle.blanks) == 4 and all(len(blank.answer) >= 4 for blank in puzzle.blanks)
    assert {blank.line for blank in puzzle.blanks} == {0, 1, 2, 3}


def test_no_puzzle_without_enough_sung_lines():
    assert make_puzzle(SYNCED[:4]) is None  # intro + 3 lignes seulement
    assert make_puzzle([]) is None


def test_blanks_are_hidden_then_found_even_with_typos_and_accents():
    puzzle = make_puzzle(SYNCED, random.Random(1))
    board = render(puzzle)
    for blank in puzzle.blanks:
        assert f"`{'_' * len(blank.word)}`" in board and blank.word not in board.replace("**", "")

    first, second = puzzle.blanks[0], puzzle.blanks[1]
    typo = first.word[:-1] + ("x" if first.word[-1] != "x" else "y") if len(first.answer) >= 5 else first.word
    found = found_blanks(f"euh {typo.upper()} et {second.word}", puzzle)
    assert found == [first, second]
    first.finder = second.finder = 1
    assert f"**{first.word}**" in render(puzzle) and found_blanks(first.word, puzzle) == []
    assert all(f"**{blank.word}**" in render(puzzle, reveal=True) for blank in puzzle.blanks)


def test_lyrics_mode_skips_songs_without_lyrics_and_plays_the_lyrics_clip(monkeypatch):
    songs = iter([Song("Sans paroles", "a"), Song("Avec paroles", "b")])

    async def next_song(pool, _titles):
        return next(pool, None)

    async def prepare(song, _info):
        song.clip = (18, 22) if song.url == "b" else None
        return song.url == "b"

    monkeypatch.setattr(clips, "next_song", next_song)
    monkeypatch.setattr(clips, "extract_stream", lambda url: {"url": url})
    song, info = asyncio.run(clips.next_playable(songs, prepare))
    assert song.title == "Avec paroles" and info == {"url": "b"}

    monkeypatch.setattr(clips, "YtdlAudio", lambda info, before_options, options: (before_options, options))
    assert clips.clip_source(info, song) == ("-ss 18", "-vn -t 22")
