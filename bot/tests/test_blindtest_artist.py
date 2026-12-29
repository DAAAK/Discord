"""Blind test « Artiste - Morceau » : l'artiste et le titre valent 0,5 point chacun, ensemble ou séparément."""
from cogs.blindtest.guess import found_parts
from cogs.blindtest.song import Song, song_parts


def parts_of(title: str, **kwargs):
    return song_parts(Song(title, "https://x", 200, **kwargs))


def test_artist_and_title_are_half_a_point_each():
    artist, title = parts_of("Ninho - Lettre à une femme (Clip officiel)")
    assert (artist.label_key, artist.shown, artist.points) == ("blindtest.part_artist", "Ninho", 0.5)
    assert (title.shown, title.points) == ("Lettre à une femme", 0.5)
    parts = [artist, title]
    assert found_parts("ninho", parts) == [artist]
    assert found_parts("lettre a une femme", parts) == [title]
    assert set(map(id, found_parts("ninho lettre à une femme", parts))) == {id(artist), id(title)}


def test_any_featured_artist_counts_and_channel_is_dropped():
    artist, title = parts_of("MHD feat. Tiakola - Pololo (Clip Officiel)")
    assert artist.shown == "MHD" and found_parts("tiakola", [artist, title]) == [artist]
    duo, _ = parts_of("Booba & Kaaris - Kalash")
    assert found_parts("kaaris", [duo]) == [duo] and found_parts("booba", [duo]) == [duo]
    _, song = parts_of("Tiakola - Cléopâtre | WpointM93120 (Clip Officiel)")
    assert song.shown == "Cléopâtre"


def test_title_alone_is_one_point_when_artist_unknown_or_given():
    [only] = parts_of("Get Lucky")
    assert (only.label_key, only.points) == ("blindtest.part_title", 1)
    [given] = parts_of("Tiakola - Cléopâtre", artist_known=True)  # /blindtest artiste:Tiakola
    assert given.points == 1 and found_parts("cleopatre", [given]) == [given]
    [odd] = parts_of("Bande organisée (feat. Naps) - Clip officiel")  # pas de vrai titre après le tiret
    assert odd.points == 1
