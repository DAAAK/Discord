from cogs.blindtest.answers import expected_answers, is_correct, normalize, song_key


def test_normalize_removes_accents_and_punctuation():
    assert normalize("  Été, à Paris !! ") == "ete a paris"
    assert normalize("Rock & Roll") == "rock et roll"


def test_youtube_title_is_cleaned():
    answers = expected_answers("Daft Punk - Around The World (Official Music Video Remastered)")
    assert "around the world" in answers
    assert "daft punk around the world" in answers


def test_good_answers_are_accepted():
    answers = expected_answers("Stromae - Alors On Danse (Official Video) [HD]")
    assert is_correct("alors on danse", answers)
    assert is_correct("Alors on danse !", answers)
    assert is_correct("alors on dance", answers)  # faute de frappe
    assert is_correct("stromae alors on danse", answers)


def test_wrong_or_too_short_answers_are_refused():
    answers = expected_answers("Stromae - Alors On Danse (Official Video)")
    assert not is_correct("stromae", answers)  # l'artiste seul ne suffit pas
    assert not is_correct("a", answers)
    assert not is_correct("on", answers)
    assert not is_correct("papaoutai", answers)


def test_featuring_and_titles_without_artist():
    answers = expected_answers("Bande organisée (feat. Naps) - Clip officiel")
    assert is_correct("bande organisee", answers)
    assert is_correct("Get Lucky", expected_answers("Get Lucky"))


def test_artist_before_or_after_the_title():
    answers = expected_answers("HIMRA - DJOROBITÉ")
    assert is_correct("djorobite himra", answers)
    assert is_correct("Himra Djorobité", answers)
    assert is_correct("djorobité", answers)
    assert is_correct("djorobite himraa", answers)  # faute de frappe
    assert not is_correct("himra", answers)


def test_artist_search_titles():
    assert is_correct("pololo", expected_answers("MHD feat. Tiakola - Pololo (Clip Officiel)"))
    assert not is_correct("mhd", expected_answers("MHD feat. Tiakola - Pololo (Clip Officiel)"))
    assert is_correct("cleopatre", expected_answers("Tiakola - Cléopâtre | WpointM93120 (Clip Officiel)"))
    assert is_correct("gasolina tiakola", expected_answers("Tiakola - Gasolina (Clip officiel) ft. Rsko"))
    assert song_key("Tiakola x Dave - Meridian (Clip officiel)") == song_key("Tiakola x Dave - Meridian (Clip officiel")
