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


def test_music_stops_right_before_the_line_to_find():
    puzzle = make_puzzle(SYNCED, random.Random(1))
    assert puzzle.lines[0] == "Je marche seul dans la ville endormie" and len(puzzle.lines) == 4
    # 2 s avant la 1re ligne (18 s) → coupé 0,4 s avant « Je chante encore… » (33 s)
    assert puzzle.start == 18 and puzzle.seconds == 14.6
    # Seule la dernière ligne est cachée : ses mots d'au moins 3 lettres (« je » reste affiché)
    assert [blank.word for blank in puzzle.blanks] == ["chante", "encore", "jusqu", "matin"]
    assert {blank.line for blank in puzzle.blanks} == {3}


def test_no_puzzle_without_enough_sung_lines():
    assert make_puzzle(SYNCED[:4]) is None  # intro + 3 lignes seulement
    assert make_puzzle([]) is None


def test_heard_lines_are_shown_and_the_next_one_is_hidden_word_by_word():
    puzzle = make_puzzle(SYNCED, random.Random(1))
    board = render(puzzle).splitlines()
    assert board[:3] == ["> Je marche seul dans la ville endormie", "> Les lumières dansent sous la pluie",
                         "> Personne ne connaît mon histoire"]
    assert board[3] == "> Je `______` `______` `_____`'au `_____`"

    found = found_blanks("CHANTÉ encor", puzzle)  # accents, majuscules et petite faute acceptés
    assert [blank.word for blank in found] == ["chante", "encore"]
    for blank in found:
        blank.finder = 1
    assert render(puzzle).splitlines()[3] == "> Je **chante** **encore** `_____`'au `_____`"
    assert found_blanks("chante", puzzle) == []  # déjà trouvé
    assert render(puzzle, reveal=True).splitlines()[3] == "> Je **chante** **encore** **jusqu**'au **matin**"


def test_lyrics_mode_skips_songs_without_lyrics_and_plays_the_lyrics_clip(monkeypatch):
    songs = iter([Song("Sans paroles", "a"), Song("Avec paroles", "b")])

    async def next_song(pool, _titles):
        return next(pool, None)

    async def prepare(song, _info):
        song.clip = (18, 14.6) if song.url == "b" else None
        return song.url == "b"

    monkeypatch.setattr(clips, "next_song", next_song)
    monkeypatch.setattr(clips, "extract_stream", lambda url: {"url": url})
    song, info = asyncio.run(clips.next_playable(songs, prepare))
    assert song.title == "Avec paroles" and info == {"url": "b"}

    monkeypatch.setattr(clips, "YtdlAudio", lambda info, before_options, options: (before_options, options))
    assert clips.clip_source(info, song) == ("-ss 18", "-vn -t 14.6")
