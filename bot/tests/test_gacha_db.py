"""Gacha (base PostgreSQL JETABLE) : délai entre tirages, collection, échanges."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 778


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


def test_gacha_cooldown_exclusive_cards_and_collection():
    async def scenario():
        db = await _fresh_database()
        try:
            async def roll(user):
                return (await db.claim_gacha_roll(G, user, 60, 3))[0]
            assert [await roll(1) for _ in range(5)] == [2, 1, 0, None, None]  # 3 tirages, puis refusé
            assert await roll(2) == 2  # un autre membre n'est pas bloqué

            await db.release_gacha_roll(G, 1)  # AniList en panne : un seul tirage rendu
            assert [await roll(1), await roll(1)] == [0, None]
            async with db.pool.acquire() as connection:  # période finie : tous les tirages reviennent
                await connection.execute("UPDATE GachaRolls SET LastRollAt = NOW() - INTERVAL '61 minutes'")
            assert await roll(1) == 2

            card = {"id": 7, "name": "Gojo", "anime": "JJK", "image": None, "rarity": "mythic", "rank": 1}
            assert await db.claim_gacha_card(G, 1, card) is True
            assert await db.claim_gacha_card(G, 1, card) is False  # déjà à lui : pas de doublon
            assert await db.claim_gacha_card(G, 2, card) is False  # exclusif : personne d'autre
            assert await db.claim_gacha_card(G + 1, 2, card) is True  # autre serveur : libre
            await db.claim_gacha_card(G, 1, {**card, "id": 8, "name": "Nobody", "rarity": "common", "rank": 4000})

            collection = await db.get_gacha_collection(G, 1)
            assert [(c["name"], c["copies"]) for c in collection] == [("Gojo", 1), ("Nobody", 1)]
            assert await db.gacha_owner(G, 7) == 1 and await db.gacha_owner(G, 99) is None
            assert await db.taken_gacha_ranks(G, 1, 5000) == {1, 4000}
            assert await db.get_gacha_collection(G, 2) == []
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_gacha_trades_are_all_or_nothing():
    async def scenario():
        db = await _fresh_database()
        try:
            def card(id_, name, rarity="common", rank=4000):
                return {"id": id_, "name": name, "anime": "A", "image": None, "rarity": rarity, "rank": rank}

            await db.claim_gacha_card(G, 1, card(7, "Gojo", "mythic", 1))
            await db.claim_gacha_card(G, 2, card(9, "Miku", "legendary", 90))

            assert (await db.search_gacha_cards(G, 1, "goj"))[0]["name"] == "Gojo"
            assert await db.trade_gacha_cards(G, 1, 7, 2, 9)  # Gojo contre Miku
            assert [c["name"] for c in await db.get_gacha_collection(G, 1)] == ["Miku"]
            assert [c["name"] for c in await db.get_gacha_collection(G, 2)] == ["Gojo"]
            assert await db.gacha_owner(G, 7) == 2  # un seul propriétaire, même après l'échange

            # Gojo n'est plus chez 1 : rien ne bouge (Miku reste chez 1)
            assert not await db.trade_gacha_cards(G, 1, 7, 2, 9)
            assert [c["name"] for c in await db.get_gacha_collection(G, 1)] == ["Miku"]

            assert await db.trade_gacha_cards(G, 1, 9, 2, None)  # cadeau
            assert [c["name"] for c in await db.get_gacha_collection(G, 2)] == ["Gojo", "Miku"]
            assert await db.get_gacha_card(G, 1, 9) is None

            # Plusieurs persos de chaque côté : 1 légendaire contre 3 épiques, tout ou rien
            for id_ in (31, 32, 33):
                await db.claim_gacha_card(G, 1, card(id_, f"E{id_}", "epic", 500))
            assert not await db.trade_gacha_cards(G, 2, [9], 1, [31, 32, 99])  # 99 n'est pas chez 1 : rien ne bouge
            assert await db.get_gacha_card(G, 1, 31) and await db.get_gacha_card(G, 2, 9)
            assert await db.trade_gacha_cards(G, 2, [9], 1, [31, 32, 33])
            assert sorted(c["name"] for c in await db.get_gacha_collection(G, 2)) == ["E31", "E32", "E33", "Gojo"]
            assert [c["name"] for c in await db.get_gacha_collection(G, 1)] == ["Miku"]
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_claim_cooldown_and_migration_to_exclusive_cards():
    async def scenario():
        db = await _fresh_database()
        try:
            assert await db.take_gacha_claim(G, 1, 120) is None
            assert await db.take_gacha_claim(G, 1, 120) is not None  # délai entre deux claims
            await db.release_gacha_claim(G, 1)
            assert await db.take_gacha_claim(G, 1, 120) is None
            assert await db.take_gacha_claim(G, 2, 0) is None and await db.take_gacha_claim(G, 2, 0) is None

            # Anciennes collections : Gojo chez 1 (le premier, 2 exemplaires) et chez 2 ; on rejoue la migration
            async with db.pool.acquire() as connection:
                await connection.execute("DROP INDEX GachaCardsOneOwner")
                await connection.execute(
                    "INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Rarity, PopularityRank, Copies, FirstAt) "
                    "VALUES ($1, 1, 7, 'Gojo', 'mythic', 1, 2, NOW() - INTERVAL '2 days'), "
                    "($1, 2, 7, 'Gojo', 'mythic', 1, 1, NOW() - INTERVAL '1 day'), ($1, 2, 8, 'Nobody', 'common', 4000, 3, NOW())",
                    G,
                )
            await db.prepare_schema(None)
            assert [c["characterid"] for c in await db.get_gacha_collection(G, 1)] == [7]
            assert [(c["characterid"], c["copies"]) for c in await db.get_gacha_collection(G, 2)] == [(8, 1)]
            assert await db.get_balance(G, 1) == 1000  # 1 Gojo en trop
            assert await db.get_balance(G, 2) == 1000 + 2 * 20  # son Gojo + 2 doublons de Nobody
            assert len(await db.get_rewards(G, 2)) == 2
            await db.prepare_schema(None)  # rejouée : plus rien à faire
            assert await db.get_balance(G, 2) == 1040
        finally:
            await db.disconnect()

    asyncio.run(scenario())


def test_reset_gacha_for_a_member_then_the_whole_server():
    async def scenario():
        db = await _fresh_database()
        try:
            def card(character, name):
                return {"id": character, "name": name, "anime": "JJK", "image": None, "rarity": "rare", "rank": 1500}
            await db.claim_gacha_card(G, 1, card(7, "Gojo"))
            await db.claim_gacha_card(G, 2, card(8, "Yuji"))
            await db.claim_gacha_card(G + 1, 1, card(7, "Gojo"))  # autre serveur : pas touché
            await db.claim_gacha_roll(G, 1, 60, 3)
            await db.take_gacha_claim(G, 1, 120)
            async with db.pool.acquire() as connection:
                await connection.execute("INSERT INTO GachaMarket (GuildId, CharacterId, SellerId, Price) VALUES ($1, 7, 1, 50)", G)
                await connection.execute("INSERT INTO GachaTrios (GuildId, UserId, Anime) VALUES ($1, 1, 'JJK')", G)

            assert await db.reset_gacha(G, 1) == 1
            assert await db.get_gacha_collection(G, 1) == [] and len(await db.get_gacha_collection(G, 2)) == 1
            assert await db.gacha_owner(G, 7) is None  # Gojo redevient libre
            assert await db.take_gacha_claim(G, 1, 120) is None  # délai de claim effacé
            async with db.pool.acquire() as connection:
                for table in ("GachaMarket", "GachaTrios", "GachaRolls"):
                    assert await connection.fetchval(f"SELECT COUNT(*) FROM {table} WHERE GuildId = $1", G) == 0, table

            assert await db.reset_gacha(G, 1) == 0  # plus rien
            assert await db.reset_gacha(G) == 1  # tout le serveur : il restait le membre 2
            assert await db.get_gacha_collection(G, 2) == []
            assert len(await db.get_gacha_collection(G + 1, 1)) == 1
        finally:
            await db.disconnect()
    asyncio.run(scenario())


def test_reset_gacha_timers_keeps_the_characters():
    async def scenario():
        db = await _fresh_database()
        try:
            card = {"id": 7, "name": "Gojo", "anime": "JJK", "image": None, "rarity": "rare", "rank": 1500}
            await db.claim_gacha_card(G, 1, card)
            await db.claim_gacha_roll(G, 1, 60, 1)
            await db.take_gacha_claim(G, 1, 120)
            await db.claim_gacha_roll(G, 2, 60, 1)
            await db.claim_gacha_roll(G + 1, 1, 60, 1)  # autre serveur : pas touché
            assert (await db.claim_gacha_roll(G, 1, 60, 1))[0] is None  # plus de tirage

            assert await db.reset_gacha_timers(G, 1) == 1
            assert (await db.claim_gacha_roll(G, 1, 60, 1))[0] == 0  # tirage rendu
            assert await db.take_gacha_claim(G, 1, 120) is None  # claim rendu
            assert len(await db.get_gacha_collection(G, 1)) == 1  # Gojo reste
            assert await db.reset_gacha_timers(G, 3) == 0  # aucun délai en cours

            assert await db.reset_gacha_timers(G) == 2  # tout le serveur : membres 1 et 2
            assert (await db.claim_gacha_roll(G + 1, 1, 60, 1))[0] is None
        finally:
            await db.disconnect()
    asyncio.run(scenario())
