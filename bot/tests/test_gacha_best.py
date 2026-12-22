"""/meilleures-cartes : page des meilleures cartes (rang, rareté, propriétaire) et propriétaires en base (JETABLE)."""
import asyncio
import os

import pytest

from cogs.gacha.anilist import Character
from cogs.gacha.best import LAST_RANK, best_embed, rarity_at
from cogs.gacha.best_command import LAST_PAGE
from database import Database


def test_a_page_shows_rank_rarity_and_owner():
    characters = [Character(i, f"Perso {i}", "Anime" if i % 2 else None, None, None) for i in range(41, 51)]
    embed = best_embed(characters, {42: 7}, 4, "fr")
    lines = embed.description.split("\n")
    assert lines[0].startswith("`#41` 🔴 **Perso 41** — *Anime*") and lines[0].endswith("🟢 libre")
    assert lines[1] == "`#42` 🔴 **Perso 42** · 👤 <@7>"
    assert "Rangs 41 à 50 sur 5 000 • Mythique" in embed.footer.text
    assert rarity_at(51).key == "legendary" and rarity_at(5000).key == "common"
    assert LAST_RANK == 5000 and LAST_PAGE == 499


URL = os.getenv("TEST_DATABASE_URL")


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
def test_owners_of_a_list_of_characters():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM GachaCards WHERE GuildId = 882")
            card = {"id": 11, "name": "Gojo", "anime": "JJK", "image": None, "url": None, "rarity": "mythic", "rank": 3}
            assert await db.claim_gacha_card(882, 5, card)
            assert await db.gacha_owners(882, [11, 12]) == {11: 5}
            assert await db.gacha_owners(883, [11]) == {}
        finally:
            await db.disconnect()
    asyncio.run(scenario())


def test_bot_api_page_for_the_website(monkeypatch):
    from types import SimpleNamespace

    from aiohttp.test_utils import make_mocked_request

    import bot_api.gacha_best as route
    from bot_api.keys import BOT

    async def page(_page, _size):
        return [Character(11, "Gojo", "JJK", "https://img/gojo.png", "https://anilist/gojo"),
                Character(12, "Levi", None, None, None)]

    async def owners(_guild, ids):
        return {11: 5}
    monkeypatch.setattr(route, "best_page", page)
    bot = SimpleNamespace(database=SimpleNamespace(gacha_owners=owners))
    request = make_mocked_request("GET", "/gacha/best?guild=1&page=5", app={BOT: bot})
    body = __import__("json").loads(asyncio.run(route.best(request)).text)
    assert body["page"] == 5 and body["lastPage"] == 499
    assert [(c["rank"], c["name"], c["rarity"], c["owner"]) for c in body["cards"]] == [
        (51, "Gojo", "legendary", "5"), (52, "Levi", "legendary", None)]
    big = __import__("json").loads(asyncio.run(route.best(
        make_mocked_request("GET", "/gacha/best?guild=1&page=6&size=50", app={BOT: bot}))).text)
    assert big["lastPage"] == 99 and big["cards"][0]["rank"] == 301 and big["cards"][0]["rarity"] == "epic"
    for bad in ("page=100&size=50", "page=0&size=30"):
        with pytest.raises(ValueError):
            asyncio.run(route.best(make_mocked_request("GET", f"/gacha/best?guild=1&{bad}", app={BOT: bot})))
    with pytest.raises(ValueError):
        asyncio.run(route.best(make_mocked_request("GET", "/gacha/best?guild=1&page=500", app={BOT: bot})))
