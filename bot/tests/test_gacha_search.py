"""/chercher-carte : copie du classement en base (JETABLE), recherche et affichage d'une ou plusieurs cartes."""
import asyncio
import os
from types import SimpleNamespace

import pytest

import cogs.gacha.ranking as ranking
from cogs.gacha.anilist import Character, AniListUnavailable
from cogs.gacha.search import search_embed
from database import Database

URL = os.getenv("TEST_DATABASE_URL")


def row(rank, character_id, name, anime="One Piece", image=None):
    return {"rank": rank, "characterid": character_id, "name": name, "anime": anime, "image": image, "url": None}


def test_one_card_found_is_shown_big_with_its_owner():
    embed = search_embed([row(3, 40, "Luffy Monkey", image="https://img/luffy.png")], {40: 7}, "luffy", "fr")
    assert embed.title == "Luffy Monkey" and embed.image.url == "https://img/luffy.png"
    assert "🔴 **Mythique** · #3" in embed.description and "<@7>" in embed.description


def test_several_cards_are_listed_unless_one_name_matches_exactly():
    rows = [row(6, 41, "Zoro Roronoa"), row(260, 42, "Zoro")]
    listed = search_embed(rows, {}, "one piece", "fr")
    assert listed.description.split("\n")[1].startswith("`#260` 🟡 **Zoro**") and "2 carte(s)" in listed.footer.text
    assert search_embed(rows, {}, "zoro", "fr").title == "Zoro"


def test_refresh_saves_each_stale_block_and_skips_anilist_failures(monkeypatch):
    saved = []

    async def stale(size, last, hours):
        assert (size, last, hours) == (50, 5000, 24)
        return [0, 7]

    async def page(number, size):
        if number == 0:
            raise AniListUnavailable("panne")
        return [Character(1, "A", None, None, None)]

    async def save(first, characters):
        saved.append((first, len(characters)))

    async def sync():
        saved.append("sync")
        return 0

    async def count():
        return 5000

    async def trios():
        saved.append("trios")
        return 2
    monkeypatch.setattr(ranking, "best_page", page)
    bot = SimpleNamespace(database=SimpleNamespace(stale_ranking_pages=stale, save_ranking=save, sync_card_animes=sync,
                                                   ranking_count=count, sync_anime_trios=trios))
    assert asyncio.run(ranking.refresh_ranking(bot, pause=0)) == 1
    assert saved == [(351, 1), "sync", "trios"]


@pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
def test_ranking_copy_finds_cards_by_name_or_anime():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM GachaRanking")
            assert await db.stale_ranking_pages(50, 150, 24) == [0, 1, 2]
            block = [Character(100 + i, f"Perso {i}", "Bleach", None, None) for i in range(50)]
            block[3] = Character(7, "Satoru Gojou", "JUJUTSU KAISEN", "https://img/gojo.png", None)
            await db.save_ranking(1, block)
            await db.save_ranking(51, [Character(7, "Satoru Gojou", "JUJUTSU KAISEN", None, None)])  # il a reculé
            assert await db.stale_ranking_pages(50, 150, 24) == [1, 2]
            assert await db.ranking_count() == 51
            found = await db.search_ranking("gojou  satoru", 10)
            assert [(r["rank"], r["name"]) for r in found] == [(51, "Satoru Gojou")]  # une fois, au rang le plus récent
            assert [r["rank"] for r in await db.search_ranking("jujutsu", 10)] == [51]
            assert [r["rank"] for r in await db.search_ranking("bleach perso 1", 3)] == [2, 11, 12]
            assert await db.search_ranking("100%_", 10) == [] and await db.search_ranking("  ", 10) == []

            # Cartes tirées avec un ancien anime (caméo) : reprennent celui du classement
            async with db.pool.acquire() as connection:
                await connection.execute("DELETE FROM GachaCards WHERE GuildId = 77")
            for user, character, anime in [(1, 7, "Assassination Classroom"), (2, 100, "Bleach"), (3, 999, "Ailleurs")]:
                await db.claim_gacha_card(77, user, {"id": character, "name": "X", "anime": anime, "image": None,
                                                     "rarity": "rare", "rank": 1})
            assert await db.sync_card_animes() == 1
            async with db.pool.acquire() as connection:
                rows = await connection.fetch("SELECT CharacterId, Anime FROM GachaCards WHERE GuildId = 77 ORDER BY 1")
            assert [tuple(r) for r in rows] == [(7, "JUJUTSU KAISEN"), (100, "Bleach"), (999, "Ailleurs")]
            trio = await db.ranking_trio("Bleach")  # les 3 mieux classés de l'anime
            assert [(c["id"], c["name"]) for c in trio] == [(100, "Perso 0"), (101, "Perso 1"), (102, "Perso 2")]

            # Trio en cache avec un perso hors du gacha (Suzuna Taki) : refait avec les persos du classement
            await db.save_gacha_anime("Bleach", None, [{"id": 5, "name": "Hors gacha", "image": None}])
            await db.save_gacha_anime("JUJUTSU KAISEN", None, [{"id": 7, "name": "Satoru Gojou", "image": None}])
            assert await db.sync_anime_trios() == 2
            assert [c["id"] for c in (await db.get_gacha_anime("Bleach"))["trio"]] == [100, 101, 102]
            assert (await db.get_gacha_anime("JUJUTSU KAISEN"))["trio"] == []  # 1 seul perso dans le gacha
            assert await db.sync_anime_trios() == 0

            # Renommage au démarrage : cartes et copie du classement, en une fois
            await db.claim_gacha_card(77, 4, {"id": 500, "name": "Y", "anime": "Naruto: Shippuden", "image": None,
                                              "rarity": "rare", "rank": 1})
            assert "Naruto: Shippuden" in await db.stored_animes()
            assert await db.rename_animes({"Naruto: Shippuden": "Naruto", "Bleach": "BLEACH"}) == 2
            async with db.pool.acquire() as connection:
                assert await connection.fetchval("SELECT Anime FROM GachaCards WHERE CharacterId = 500") == "Naruto"
                assert await connection.fetchval("SELECT COUNT(*) FROM GachaRanking WHERE Anime = 'BLEACH'") == 49  # 50 moins Gojo
        finally:
            await db.disconnect()
    asyncio.run(scenario())
