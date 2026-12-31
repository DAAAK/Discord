"""Collections par anime : résumé, page d'un anime (trio, chez les autres) et trio légendaire."""
import asyncio
from types import SimpleNamespace

from cogs.gacha import trio
from cogs.gacha.anime_info import parse_anime
from cogs.gacha.anime_pages import anime_embed, summary_embed, trio_text

LUFFY, ZORO, SANJI = ({"id": 40, "name": "Luffy", "image": None}, {"id": 62, "name": "Zoro", "image": None},
                      {"id": 305, "name": "Sanji", "image": None})
INFO = {"anime": "ONE PIECE", "cover": "https://img/op.jpg", "trio": [LUFFY, ZORO, SANJI]}


def member(user_id=1, name="Dak"):
    return SimpleNamespace(id=user_id, display_name=name, mention=f"<@{user_id}>", guild=SimpleNamespace(id=5),
                           display_avatar=SimpleNamespace(url="https://a"))


def card(user_id, character_id, name, rarity="rare"):
    return {"userid": user_id, "characterid": character_id, "name": name, "anime": "ONE PIECE", "rarity": rarity}


def test_anilist_answer_gives_title_and_cover():
    raw = {"data": {"Character": {"media": {"edges": [{"characterRole": "MAIN", "node": {
        "title": {"romaji": "ONE PIECE", "english": None}, "coverImage": {"large": "https://img/op.jpg"}}}]}}}}
    info = parse_anime(raw)
    assert (info.title, info.cover) == ("ONE PIECE", "https://img/op.jpg")
    assert parse_anime({"data": {"Character": {"media": {"edges": []}}}}) is None


def test_summary_lists_animes_with_the_trio_trophy():
    embed = summary_embed(member(), [("ONE PIECE", 5), ("Naruto", 2)], {"ONE PIECE"}, "fr")
    assert embed.description.split("\n") == ["🏆 **ONE PIECE** · 5 perso(s)", "**Naruto** · 2 perso(s)"]


def test_anime_page_shows_the_trio_and_who_has_the_others():
    cards = [card(1, 40, "Luffy", "mythic"), card(2, 62, "Zoro"), card(3, 999, "Robin")]
    text = anime_embed(member(), "ONE PIECE", cards, INFO, "fr").description
    assert "**Luffy**" in text
    assert "✅ Luffy · 🔁 Zoro (<@2>) · ⬜ Sanji (libre)" in text
    assert "Zoro (<@2>), Robin (<@3>)" in text
    assert trio_text([], {}, 1, "fr") == ""


def fake_bot(cards, done=(), economy=True):
    paid, recorded = [], []

    async def anime_counts(_guild, user_id):
        mine = [c for c in cards if c["userid"] == user_id]
        return [("ONE PIECE", len(mine))] if mine else []

    async def anime_cards(_guild, _anime):
        return cards

    async def trios(*_):
        return set(done)

    async def record(guild, user, anime):
        recorded.append(anime)
        return True

    async def add_coins(guild, user, amount):
        paid.append((user, amount))

    async def get_anime(_anime):
        return INFO

    async def options(_guild, module):
        return {"trioCoins": 1500} if module == "gacha" else {"currencyEmoji": "🪙"}

    async def enabled(_guild, module):
        return economy

    async def language(_guild):
        return "fr"

    database = SimpleNamespace(gacha_anime_counts=anime_counts, gacha_anime_cards=anime_cards, gacha_trios=trios,
                               record_gacha_trio=record, add_coins=add_coins, get_gacha_anime=get_anime)
    settings = SimpleNamespace(options=options, is_enabled=enabled, language=language)
    return SimpleNamespace(database=database, guild_settings=settings), paid, recorded


class Channel:
    def __init__(self):
        self.sent = []

    async def send(self, embed, allowed_mentions):
        self.sent.append(embed.description)


def test_gathering_the_trio_pays_the_bonus_once():
    cards = [card(1, 40, "Luffy"), card(1, 62, "Zoro"), card(1, 305, "Sanji")]
    bot, paid, recorded = fake_bot(cards)
    channel = Channel()
    asyncio.run(trio.check_trios(bot, member(), channel))
    assert recorded == ["ONE PIECE"] and paid == [(1, 1500)]
    assert channel.sent[0].startswith("🏆 **Trio légendaire !** <@1> a réuni Luffy, Zoro, Sanji (ONE PIECE).")

    bot, paid, recorded = fake_bot(cards, done={"ONE PIECE"})  # déjà récompensé
    asyncio.run(trio.check_trios(bot, member(), Channel()))
    assert recorded == [] and paid == []


def test_no_trio_without_all_three():
    cards = [card(1, 40, "Luffy"), card(1, 62, "Zoro"), card(1, 999, "Robin"), card(2, 305, "Sanji")]
    bot, paid, recorded = fake_bot(cards)
    asyncio.run(trio.check_trios(bot, member(), Channel()))
    assert recorded == [] and paid == []


def test_trio_only_has_characters_of_the_gacha(monkeypatch):
    """Le trio vient du classement (top 5 000), pas de la liste AniList de l'anime : jamais de perso impossible à tirer."""
    import cogs.gacha.trio as trio_module
    from cogs.gacha.anime_info import AnimeInfo

    async def anime_of(character_id):
        return AnimeInfo("Eyeshield 21", "https://img/e21.jpg")
    saved, state = {}, {"count": 5000, "ranked": [{"id": 945, "name": "Youichi Hiruma", "image": None}]}

    async def get(anime):
        return saved.get(anime)

    async def save(anime, cover, trio):
        saved[anime] = {"anime": anime, "cover": cover, "trio": trio}

    async def ranked(anime):
        return state["ranked"]

    async def count():
        return state["count"]
    monkeypatch.setattr(trio_module, "anime_of", anime_of)
    database = SimpleNamespace(get_gacha_anime=get, save_gacha_anime=save, ranking_trio=ranked, ranking_count=count)
    bot = SimpleNamespace(database=database)

    state["count"] = 100  # classement pas encore copié : rien n'est gardé
    assert asyncio.run(trio_module.anime_info(bot, "Eyeshield 21", 945))["trio"] == [] and not saved
    state["count"] = 5000  # moins de 3 persos dans le gacha : pas de trio
    assert asyncio.run(trio_module.anime_info(bot, "Eyeshield 21", 945)) == {"anime": "Eyeshield 21",
                                                                             "cover": "https://img/e21.jpg", "trio": []}
    state["ranked"] = [{"id": i, "name": f"P{i}", "image": None} for i in (1, 2, 3)]
    assert [c["id"] for c in asyncio.run(trio_module.anime_info(bot, "Bleach", 1))["trio"]] == [1, 2, 3]
