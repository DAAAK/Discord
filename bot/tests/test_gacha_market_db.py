"""Marché gacha en base (JETABLE) : vente, prix changé, achat (pièces et perso), classements."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_sell_buy_and_rankings():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)
            for character, user, rarity in [(40, 1, "mythic"), (62, 1, "rare"), (305, 2, "common")]:
                card = {"id": character, "name": str(character), "anime": "ONE PIECE", "image": None,
                        "rarity": rarity, "rank": character}
                assert await db.claim_gacha_card(9, user, card)
            await db.add_coins(9, 2, 500)

            assert await db.sell_gacha_card(9, 2, 40, 100) is False  # pas à lui
            assert await db.sell_gacha_card(9, 1, 40, 300) is True
            assert await db.sell_gacha_card(9, 1, 40, 400) is True  # nouveau prix
            assert [(s["characterid"], s["price"]) for s in await db.gacha_market(9)] == [(40, 400)]
            assert await db.gacha_market(9, "zzz") == []

            assert (await db.buy_gacha_card(9, 1, 40))["status"] == "own"
            assert (await db.buy_gacha_card(9, 2, 40, 300))["status"] == "price"
            assert (await db.buy_gacha_card(9, 2, 62))["status"] == "gone"
            await db.sell_gacha_card(9, 1, 62, 1000)
            assert (await db.buy_gacha_card(9, 2, 62))["status"] == "poor"

            result = await db.buy_gacha_card(9, 2, 40, 400)
            assert (result["status"], result["seller"], result["price"]) == ("ok", 1, 400)
            assert (await db.get_balance(9, 1), await db.get_balance(9, 2)) == (400, 100)
            assert [s["characterid"] for s in await db.gacha_market(9)] == [62]
            assert await db.cancel_gacha_sale(9, 1, 62) is True
            assert await db.gacha_market(9) == []

            points = {"mythic": 100, "rare": 3, "common": 1}
            assert [(r["userid"], r["value"], r["cards"]) for r in await db.gacha_value_ranking(9, points)] == [
                (2, 101, 2), (1, 3, 1)]
            await db.record_gacha_trio(9, 1, "ONE PIECE")
            assert [(r["userid"], r["trios"], r["animes"]) for r in await db.gacha_trio_ranking(9)] == [
                (1, 1, ["ONE PIECE"])]
        finally:
            await db.disconnect()
    asyncio.run(scenario())
