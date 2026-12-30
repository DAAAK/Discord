import json
import random

from cogs.gacha.anilist import parse_character
from cogs.gacha.rarity import GACHA_PATH, RARITIES, roll_rank, roll_rarity


def test_rarities_cover_the_whole_pool_and_add_up_to_100():
    pool = json.loads(GACHA_PATH.read_text(encoding="utf-8"))["pool"]
    ranks = sorted((r.first_rank, r.last_rank) for r in RARITIES)

    assert ranks[0][0] == 1 and ranks[-1][1] == pool
    assert all(previous[1] + 1 == current[0] for previous, current in zip(ranks, ranks[1:]))
    assert round(sum(r.chance for r in RARITIES), 6) == 100  # arrondi : 0.25 + 63.75… en nombres à virgule


def test_rarer_means_more_xp_and_rolls_stay_in_range():
    by_chance = sorted(RARITIES, key=lambda r: r.chance)
    assert [r.xp for r in by_chance] == sorted((r.xp for r in RARITIES), reverse=True)

    rng = random.Random(1)
    rolls = [roll_rarity(rng=rng) for _ in range(10_000)]
    common = sum(r.key == "common" for r in rolls) / len(rolls)
    assert 0.55 < common < 0.65

    for rarity in RARITIES:
        assert rarity.first_rank <= roll_rank(rarity, rng) <= rarity.last_rank


def test_anilist_character_is_parsed():
    raw = {"id": 127212, "name": {"full": "Satoru Gojou"}, "image": {"large": "https://img/gojo.png"},
           "siteUrl": "https://anilist.co/character/127212",
           "media": {"edges": [{"characterRole": "MAIN", "node": {"title": {"romaji": "Jujutsu Kaisen", "english": "JUJUTSU KAISEN"}}}]}}
    character = parse_character(raw)

    assert (character.name, character.anime, character.image) == ("Satoru Gojou", "JUJUTSU KAISEN", "https://img/gojo.png")
    assert parse_character({"id": 1, "name": {"full": "X"}, "media": {"edges": []}}).anime is None


def test_a_cameo_is_not_the_characters_anime():
    """Saiki et Kuroko font un caméo (BACKGROUND) dans Assassination Classroom, plus populaire que leur anime."""
    def edge(role, title):
        return {"characterRole": role, "node": {"title": {"romaji": title, "english": None}}}
    cameo = edge("BACKGROUND", "Ansatsu Kyoushitsu 2nd Season")
    kuroko = {"id": 1, "name": {"full": "Tetsuya Kuroko"}, "media": {"edges": [cameo, edge("MAIN", "Kuroko no Basket")]}}
    assert parse_character(kuroko).anime == "Kuroko no Basket"
    extra = {"id": 2, "name": {"full": "X"}, "media": {"edges": [cameo]}}  # que des caméos : la plus populaire
    assert parse_character(extra).anime == "Ansatsu Kyoushitsu 2nd Season"


def test_gacha_command_shows_rolls_left_then_the_refill_time():
    import asyncio
    from datetime import datetime, timezone
    from types import SimpleNamespace

    from cogs.gacha.roll import GachaRollCommand

    async def scenario():
        rolls, shown, refused = iter([4, 0, None]), [], []

        async def value(result):
            return result

        async def roll_for_claim(_interaction, _rarity, rolls_left):
            shown.append(rolls_left)
            return True

        async def send_message(text, **_kw):
            refused.append(text)

        when = datetime(2030, 1, 1, tzinfo=timezone.utc)
        settings = SimpleNamespace(
            language=lambda *_: value("fr"), channel_for=lambda *_: value(None), is_enabled=lambda *_: value(False),
            options=lambda *_: value({"cooldownMinutes": 60, "rollsPerCooldown": 5}))
        database = SimpleNamespace(claim_gacha_roll=lambda *_: value((next(rolls), when)),
                                   use_gacha_ticket=lambda *_: value(None))
        cog = GachaRollCommand()
        cog.bot, cog.roll_for_claim = SimpleNamespace(guild_settings=settings, database=database), roll_for_claim
        guild = SimpleNamespace(id=1)
        inter = SimpleNamespace(guild_id=1, guild=guild, user=SimpleNamespace(id=1, guild=guild), channel_id=5,
                                client=cog.bot,
                                response=SimpleNamespace(defer=lambda: value(None), send_message=send_message))
        for _ in range(3):
            await GachaRollCommand.gacha.callback(cog, inter)
        assert "4/5" in shown[0] and "0/5" in shown[1] and len(shown) == 2
        assert refused == [f"⏳ Tu as utilisé tes 5 tirage(s). Recharge <t:{int(when.timestamp())}:R>."]
    asyncio.run(scenario())


def test_server_chances_from_the_website_are_used():
    import asyncio
    from types import SimpleNamespace
    from cogs.gacha.rarity import BY_KEY, guild_chances, roll_rarity_at_least

    async def options(_guild, _module):  # serveur où le site a mis 100 % de Mythique
        return {"chanceMythic": 100, "chanceLegendary": 0, "chanceEpic": 0, "chanceRare": 0, "chanceCommon": 0}
    bot = SimpleNamespace(guild_settings=SimpleNamespace(options=options))
    chances = asyncio.run(guild_chances(bot, 1))
    rng = random.Random(3)

    assert {roll_rarity(chances, rng).key for _ in range(200)} == {"mythic"}
    assert roll_rarity_at_least("rare", chances, rng).key == "mythic"
    only_common = {**chances, "mythic": 0, "common": 100}
    assert roll_rarity_at_least("rare", only_common, rng) is BY_KEY["rare"]  # rien au-dessus possible : la rareté garantie
    assert BY_KEY["mythic"].chance == 0.25  # par défaut (shared/modules.json)
