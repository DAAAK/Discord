import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from cogs.blindtest import round as round_module
from cogs.blindtest.answers import is_correct
from cogs.blindtest.catalog import ANIME, DISNEY, catalog_songs
from cogs.blindtest.game import BlindtestGame
from cogs.blindtest.song import Song, song_parts


def test_theme_picks_the_right_catalog_and_language():
    assert {s.kind for s in catalog_songs("disney français", "en")} == {"disney"}
    assert "Libérée, délivrée" in {s.title for s in catalog_songs("Disney (version française)", "en")}
    assert "Let It Go" in {s.title for s in catalog_songs("disney vo", "fr")}
    assert "Let It Go" in {s.title for s in catalog_songs("disney", "en")}  # langue du serveur par défaut
    assert len(catalog_songs("anime", "fr")) == len(ANIME)
    assert catalog_songs("rap français", "fr") is None  # recherche YouTube libre


def test_catalog_entries_are_complete():
    for entry in DISNEY:
        assert entry["film"] and entry["filmEn"] and entry["fr"] and entry["en"]
    for entry in ANIME:
        assert entry["anime"] and entry["song"] and entry["artist"]


def test_catalog_song_has_two_parts_with_aliases():
    work, title = song_parts(next(s for s in catalog_songs("anime", "fr") if s.title == "Guren no Yumiya"))
    assert is_correct("attack on titan", work.answers) and is_correct("snk", work.answers)
    assert is_correct("l'attaque des titans", work.answers)
    assert is_correct("guren no yumiya", title.answers) and not is_correct("guren no yumiya", work.answers)

    work, title = song_parts(next(s for s in catalog_songs("disney français", "fr") if s.title == "Libérée, délivrée"))
    assert is_correct("la reine des neiges", work.answers) and is_correct("frozen", work.answers)
    assert is_correct("liberee delivree", title.answers) and is_correct("let it go", title.answers)

    fma = song_parts(Song("Again", "x", kind="anime", work="Fullmetal Alchemist: Brotherhood"))[0]
    assert is_correct("fullmetal alchemist", fma.answers)


def test_youtube_song_has_the_artist_and_the_title():
    parts = song_parts(Song("Tiakola - Meuda (Clip officiel)", "x"))  # 0,5 point chacun (test_blindtest_artist)
    assert len(parts) == 2 and is_correct("tiakola", parts[0].answers) and is_correct("meuda", parts[1].answers)


def test_round_gives_half_a_point_per_part_to_whoever_finds_it(monkeypatch):
    song = Song("Gurenge", "x", kind="anime", work="Demon Slayer", work_aliases=("Kimetsu no Yaiba",))
    sent, rewarded = [], []

    def message(user_id, text, late=False):
        async def react(_emoji): ...
        sent_at = datetime.now(timezone.utc) + timedelta(seconds=60 if late else 0)  # late : envoyé après la fin
        return SimpleNamespace(channel=SimpleNamespace(id=1), content=text, add_reaction=react, created_at=sent_at,
                               author=SimpleNamespace(id=user_id, bot=False, mention=f"<@{user_id}>"))

    inbox = [message(1, "naruto"), message(1, "kimetsu no yaiba"), message(2, "kimetsu"), message(3, "gurenge", late=True),
             message(2, "gurenge")]

    def add_listener(listener, _name):  # le salon reçoit les messages dès que la manche écoute
        for candidate in inbox:
            asyncio.get_running_loop().create_task(listener(candidate))

    def remove_listener(_listener, _name):
        pass

    async def playing(_voice, _pool):
        return song

    async def send(text=None, **_):
        sent.append(text)

    voice = SimpleNamespace(play=lambda _source: None, is_playing=lambda: False)
    game = BlindtestGame(SimpleNamespace(add_listener=add_listener, remove_listener=remove_listener), SimpleNamespace(id=1, send=send, guild=SimpleNamespace(id=1)), voice, [song], 1, "fr")

    async def reward(member, _points=1):
        rewarded.append(member.id)

    game._reward = reward
    monkeypatch.setattr(round_module, "play_next", playing)
    monkeypatch.setattr(round_module, "ANSWER_SECONDS", 0.2)
    monkeypatch.setattr(round_module, "LATE_SECONDS", 0.1)

    assert asyncio.run(game._round(1))
    assert game.scores == {1: 0.5, 2: 0.5} and rewarded == [1, 2]  # l'œuvre et le titre : 0,5 point chacun
    assert "l'anime" in sent[0] and "le titre" in sent[0]  # ce qu'il faut trouver
    assert "Demon Slayer" in sent[1] and "Gurenge" in sent[2]
    assert len(sent) == 3  # tout a été trouvé : pas de « temps écoulé »


def test_clip_that_does_not_start_gets_a_fresh_link(monkeypatch):
    from cogs.blindtest import clips

    songs = [Song("A", "a"), Song("B", "b")]
    plays, extracts = [], []

    async def playable(pool, _prepare=None):
        song = next(pool, None)
        return song and (song, f"{song.url}-1")

    def extract(url):
        extracts.append(url)
        return f"{url}-2"

    class Voice:  # le lien « a-1 » est refusé, « a-2 » marche ; « b » ne marche jamais
        playing = False

        def play(self, source):
            plays.append(source)
            self.playing = source == "a-2"

        def is_playing(self):
            return self.playing

    monkeypatch.setattr(clips, "next_playable", playable)
    monkeypatch.setattr(clips, "extract_stream", extract)
    monkeypatch.setattr(clips, "clip_source", lambda info, *_: info)
    monkeypatch.setattr(clips, "STARTUP_CHECK", 0)

    assert asyncio.run(clips.play_next(Voice(), iter(songs))).title == "A"
    assert plays == ["a-1", "a-2"] and extracts == ["a"]

    plays.clear()
    assert asyncio.run(clips.play_next(Voice(), iter(songs[1:]))) is None  # B ne démarre pas, plus de morceaux
    assert plays == ["b-1", "b-2"]


def test_cartoons_theme_only_asks_for_the_cartoon():
    from cogs.blindtest.catalog import CARTOONS
    from cogs.blindtest.verify import video_matches
    from cogs.blindtest.catalog import ALL_TITLES

    for theme in ("Cartoons (génériques FR)", "dessins animés", "nickelodeon"):
        assert {s.kind for s in catalog_songs(theme, "fr")} == {"cartoon"}
    assert len(catalog_songs("cartoon", "en")) == len(CARTOONS)
    assert all(entry["cartoon"] for entry in CARTOONS)

    phineas = next(s for s in catalog_songs("cartoon", "fr") if s.work == "Phinéas et Ferb")
    parts = song_parts(phineas)
    assert len(parts) == 1 and is_correct("phineas and ferb", parts[0].answers)
    assert is_correct("phineas et ferb", parts[0].answers)
    assert video_matches("Phinéas et Ferb - Générique (VF)", phineas, ALL_TITLES)
    assert not video_matches("Générique Kim Possible", phineas, ALL_TITLES)
    assert not video_matches("Génériques Disney Channel : Phinéas et Ferb, Kim Possible", phineas, ALL_TITLES)

    from cogs.blindtest.verify import is_french_theme
    assert is_french_theme("Phinéas et Ferb - Générique") and is_french_theme("Hey Arnold Intro (French, V1)")
    assert not is_french_theme("Dexter's Laboratory Intro") and not is_french_theme("Le laboratoire de Dexter - générique fin")
    assert not is_french_theme("American Dragon - Jake Long - samedi 7 avril 17H35 - Français")


def test_every_cartoon_plays_its_hand_picked_french_video():
    from cogs.blindtest.catalog import CARTOONS
    from cogs.blindtest.verify import SEARCH

    for entry in CARTOONS:
        assert entry["url"].startswith("https://www.youtube.com/watch?v="), entry["cartoon"]
    songs = catalog_songs("cartoon", "fr")
    assert not any(SEARCH.match(song.url) for song in songs)  # jouées telles quelles, sans recherche


def test_cartoon_answer_is_word_for_word_with_small_typos():
    from cogs.blindtest.guess import found_parts
    from cogs.blindtest.song import Song

    titans = song_parts(Song("Générique", "x", kind="cartoon", work="Teen Titans Go", work_aliases=("Teen Titans Go!",)))
    phineas = song_parts(Song("Générique", "x", kind="cartoon", work="Phinéas et Ferb",
                              work_aliases=("Phineas and Ferb",)))
    assert found_parts("teen titans go", titans) and found_parts("Teen Titanns Go !", titans)  # faute de frappe
    assert not found_parts("teen titans", titans)  # un autre cartoon
    assert not found_parts("teen titans ga", titans)  # mot court : exact
    assert found_parts("phinas et ferb", phineas) and found_parts("phineas and ferb", phineas)
    assert not found_parts("phineas", phineas) and not found_parts("ferb", phineas)
    assert not found_parts("c'est phineas et ferb", phineas)  # pas une phrase autour


def test_catalog_songs_already_heard_come_last():
    from cogs.blindtest import recent

    songs = catalog_songs("cartoon", "fr")
    recent.remember(42, songs[0])
    recent.remember(42, songs[1])
    recent.remember(42, songs[0])  # rejoué : maintenant le plus récent
    order = recent.fresh_first(42, songs)
    assert order[-2:] == [songs[1], songs[0]] and order[:-2] == songs[2:]
    assert recent.fresh_first(7, songs) == songs  # autre serveur : rien d'entendu
    recent.remember(42, Song("Meuda", "x"))  # recherche YouTube libre : pas retenue
    assert len(recent._heard[42]) == 2


def test_no_lyrics_mode_for_cartoons_and_french_disney():
    from cogs.blindtest.catalog import title_only
    from cogs.blindtest.choices import mode_choices

    assert title_only("Cartoons (génériques FR)", "fr") and title_only("Disney (version française)", "en")
    assert title_only("disney", "fr") and not title_only("disney anglais", "fr") and not title_only("disney", "en")
    assert not title_only("rap français", "fr") and not title_only(None, "fr")

    async def language(_guild):
        return "fr"

    def typing(theme):
        return SimpleNamespace(guild_id=1, namespace=SimpleNamespace(theme=theme), client=SimpleNamespace(
            guild_settings=SimpleNamespace(language=language)))
    assert asyncio.run(mode_choices(typing("Cartoons (génériques FR)"), "")) == []  # rien à choisir
    assert [choice.value for choice in asyncio.run(mode_choices(typing("rap US"), ""))] == ["title", "lyrics"]
