import json
import random

from cogs.gacha.anilist import parse_character
from cogs.gacha.rarity import GACHA_PATH, RARITIES, roll_rank, roll_rarity


def test_rarities_cover_the_whole_pool_and_add_up_to_100():
    pool = json.loads(GACHA_PATH.read_text(encoding="utf-8"))["pool"]
    ranks = sorted((r.first_rank, r.last_rank) for r in RARITIES)

    assert ranks[0][0] == 1 and ranks[-1][1] == pool
    assert all(previous[1] + 1 == current[0] for previous, current in zip(ranks, ranks[1:]))
    assert sum(r.chance for r in RARITIES) == 100


def test_rarer_means_more_xp_and_rolls_stay_in_range():
    by_chance = sorted(RARITIES, key=lambda r: r.chance)
    assert [r.xp for r in by_chance] == sorted((r.xp for r in RARITIES), reverse=True)

    rng = random.Random(1)
    rolls = [roll_rarity(rng) for _ in range(10_000)]
    common = sum(r.key == "common" for r in rolls) / len(rolls)
    assert 0.55 < common < 0.65

    for rarity in RARITIES:
        assert rarity.first_rank <= roll_rank(rarity, rng) <= rarity.last_rank


def test_anilist_character_is_parsed():
    raw = {"id": 127212, "name": {"full": "Satoru Gojou"}, "image": {"large": "https://img/gojo.png"},
           "siteUrl": "https://anilist.co/character/127212",
           "media": {"nodes": [{"title": {"romaji": "Jujutsu Kaisen", "english": "JUJUTSU KAISEN"}}]}}
    character = parse_character(raw)

    assert (character.name, character.anime, character.image) == ("Satoru Gojou", "JUJUTSU KAISEN", "https://img/gojo.png")
    assert parse_character({"id": 1, "name": {"full": "X"}, "media": {"nodes": []}}).anime is None
