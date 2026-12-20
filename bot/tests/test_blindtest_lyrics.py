import asyncio
import random

from cogs.blindtest import clips
from cogs.blindtest.answers import is_exact
from cogs.blindtest.lyrics_puzzle import make_puzzle, render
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


def test_fast_rap_gets_more_lines_so_there_is_time_to_read():
    fast = [(20.0 + 2 * n, f"Ligne rapide numero {n} avec plusieurs mots") for n in range(8)]
    puzzle = make_puzzle(fast, random.Random(1))
    assert len(puzzle.lines) == 5  # 4 lignes entendues (8 s de chant) avant la ligne à trouver
    assert puzzle.seconds >= 8


def test_no_puzzle_without_enough_sung_lines():
    assert make_puzzle(SYNCED[:4]) is None  # intro + 3 lignes seulement
    assert make_puzzle([]) is None


def test_heard_lines_are_shown_and_the_next_one_is_hidden():
    puzzle = make_puzzle(SYNCED, random.Random(1))
    board = render(puzzle).splitlines()
    assert board[:3] == ["> Je marche seul dans la ville endormie", "> Les lumières dansent sous la pluie",
                         "> Personne ne connaît mon histoire"]
    assert board[3] == "> Je `______` `______` `_____`'au `_____`"
    puzzle.finder = 1
    assert render(puzzle).splitlines()[3] == "> Je **chante** **encore** **jusqu**'au **matin**"


KHO = [(20.0, "Même blindé au max"), (23.0, "Oh no, tu lui paie sa cons'"), (26.0, "Tu souris jaune comme un smiley"),
       (29.0, "Si t'es mon kho, j'suis ton kho (Sale!)"), (32.0, "Suite")]


def test_only_the_exact_line_wins():
    puzzle = make_puzzle(KHO, random.Random(1))
    assert puzzle.points == 5  # mon, kho, suis, ton, kho : « Si », « es » restent affichés
    assert render(puzzle).splitlines()[3] == "> Si t'es `___` `___`, j'`____` `___` `___` (Sale!)"

    assert not is_exact("si t'es mon bro, j'suis ton bro", puzzle)  # « mon », « suis », « ton » ne suffisent plus
    assert not is_exact("kho", puzzle) and not is_exact("si tes mon kho", puzzle)
    assert is_exact("Si t’es mon kho, j'suis ton kho", puzzle)
    assert is_exact("SI TES MON KHO JSUIS TON KHO", puzzle)  # majuscules, ponctuation, espaces ignorés
    assert is_exact("si t'es mon khô j suis ton kho (sale)", puzzle)  # les chœurs ne comptent pas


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


def test_song_is_skipped_when_it_is_not_the_lyrics_recording(monkeypatch):
    from cogs.blindtest import lyrics_round
    from cogs.music.lyrics.lrclib import Lyrics

    async def lyrics(*_args):
        return Lyrics(SYNCED, "", 205)

    monkeypatch.setattr(lyrics_round, "find_lyrics", lyrics)
    clip = Song("Van Halen (Clip Officiel)", "a", 231)  # intro de clip : 26 s de plus que l'album
    assert not asyncio.run(lyrics_round.prepare_lyrics(clip, {}))

    album = Song("Van Halen", "b", 206)
    assert asyncio.run(lyrics_round.prepare_lyrics(album, {"artist": "Kaaris", "track": "Van Halen"}))
    assert album.title == "Kaaris - Van Halen" and album.clip == (album.puzzle.start, album.puzzle.seconds)
