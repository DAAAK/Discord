import json
from pathlib import Path

from cogs.gacha.anilist import parse_character
from cogs.gacha.franchises import FRANCHISES, franchise, is_grouped


def test_parts_of_a_series_count_as_one_anime():
    assert franchise("JoJo's Bizarre Adventure: Golden Wind") == "JoJo's Bizarre Adventure"
    assert franchise("JoJo’s Bizarre Adventure: Part 8—JoJolion") == "JoJo's Bizarre Adventure"  # apostrophe courbe
    assert franchise("Naruto: Shippuden") == "Naruto" and franchise("Dragon Ball Z") == "Dragon Ball"
    assert franchise("My Hero Academia Season 4") == "My Hero Academia"
    assert franchise("Persona4 the Golden ANIMATION") == "Persona 4" and franchise("Bakemonogatari") == "Monogatari"


def test_other_animes_and_spin_offs_keep_their_title():
    assert franchise("ONE PIECE") == "ONE PIECE" and franchise(None) is None
    assert franchise("Boruto: Naruto Next Generations") == "Boruto: Naruto Next Generations"
    assert franchise("My Hero Academia: Vigilantes") == "My Hero Academia: Vigilantes"
    assert franchise("Sword Art Online Alternative: Gun Gale Online") == "Sword Art Online Alternative: Gun Gale Online"
    assert franchise("BanG Dream! It's MyGO!!!!!") == "BanG Dream! It's MyGO!!!!!"
    assert franchise("Freezing") == "Freezing" and franchise("Overlord II") == "Overlord"  # un mot entier, pas un bout
    assert is_grouped("Naruto") and not is_grouped("ONE PIECE")


def test_drawn_card_gets_the_series_name():
    raw = {"id": 1, "name": {"full": "Giorno Giovanna"},
           "media": {"edges": [{"characterRole": "MAIN", "node": {"title": {"english": "JoJo's Bizarre Adventure: Golden Wind"}}}]}}
    assert parse_character(raw).anime == "JoJo's Bizarre Adventure"


def test_franchise_list_is_well_formed():
    names = [entry["name"] for entry in FRANCHISES]
    assert len(names) == len(set(names))
    raw = json.loads((Path(__file__).resolve().parents[2] / "shared" / "anime_franchises.json").read_text(encoding="utf-8"))
    assert all(entry["match"] and all(prefix == prefix.lower() for prefix in entry["match"]) for entry in raw["franchises"])


def test_startup_renames_only_the_grouped_animes():
    import asyncio
    from types import SimpleNamespace
    from cogs.gacha.franchises import regroup_animes
    renamed = []

    async def stored():
        return ["Naruto: Shippuden", "ONE PIECE", "Naruto", "Dragon Ball Z"]

    async def rename(renames):
        renamed.append(renames)
        return 7
    bot = SimpleNamespace(database=SimpleNamespace(stored_animes=stored, rename_animes=rename))
    assert asyncio.run(regroup_animes(bot)) == 7
    assert renamed == [{"Naruto: Shippuden": "Naruto", "Dragon Ball Z": "Dragon Ball"}]
