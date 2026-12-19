from cogs.blindtest.guess import found_parts
from cogs.blindtest.song import Song, song_parts

NARUTO = song_parts(Song("Blue Bird", "x", kind="anime", work="Naruto Shippuden", work_aliases=("Naruto",)))
AOT = song_parts(Song("Guren no Yumiya", "x", kind="anime", work="L'Attaque des Titans",
                      work_aliases=("Attack on Titan", "Shingeki no Kyojin", "SNK", "AOT")))
FROZEN = song_parts(Song("Libérée, délivrée", "x", kind="disney", work="La Reine des neiges",
                         work_aliases=("Frozen",), title_aliases=("Let It Go",)))


def labels(guess, parts):
    return [part.label_key.split("_")[-1] for part in found_parts(guess, parts)]


def test_one_message_can_find_both_parts_in_any_order():
    assert labels("naruto blue bird", NARUTO) == ["anime", "title"]
    assert sorted(labels("Blue Bird - Naruto", NARUTO)) == ["anime", "title"]
    assert sorted(labels("snk / guren no yumiya", AOT)) == ["anime", "title"]
    assert sorted(labels("liberee delivree la reine des neiges", FROZEN)) == ["film", "title"]
    assert sorted(labels("blue brid naruto", NARUTO)) == ["anime", "title"]  # petite faute


def test_one_part_alone_still_works():
    assert labels("naruto", NARUTO) == ["anime"]
    assert labels("blue bird", NARUTO) == ["title"]
    assert labels("c'est let it go", FROZEN) == ["title"]


def test_no_false_positive():
    assert labels("bleach", NARUTO) == []
    assert labels("je sais pas du tout", AOT) == []
    assert labels("snack", AOT) == []  # « snk » court : exact seulement
