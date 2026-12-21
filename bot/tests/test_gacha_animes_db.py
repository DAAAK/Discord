"""Collections par anime en base (JETABLE) : compte par anime, cache AniList, trio récompensé une fois."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_animes_counts_cache_and_trio_once():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)
            for character, user, anime in [(40, 1, "ONE PIECE"), (62, 1, "ONE PIECE"), (17, 1, "Naruto"),
                                           (305, 2, "ONE PIECE")]:
                card = {"id": character, "name": str(character), "anime": anime, "image": None, "rarity": "rare",
                        "rank": character}
                assert await db.claim_gacha_card(9, user, card)

            assert await db.gacha_anime_counts(9, 1) == [("ONE PIECE", 2), ("Naruto", 1)]
            assert [(c["userid"], c["characterid"]) for c in await db.gacha_anime_cards(9, "one piece")] == [
                (1, 40), (1, 62), (2, 305)]

            assert sorted(await db.missing_gacha_animes(10)) == [("Naruto", 17), ("ONE PIECE", 40)]
            await db.save_gacha_anime("ONE PIECE", "https://img", [{"id": 40, "name": "Luffy", "image": None}])
            assert (await db.get_gacha_anime("ONE PIECE"))["trio"][0]["name"] == "Luffy"
            assert await db.missing_gacha_animes(10) == [("Naruto", 17)]

            assert await db.record_gacha_trio(9, 1, "ONE PIECE") is True
            assert await db.record_gacha_trio(9, 1, "ONE PIECE") is False
            assert await db.gacha_trios(9, 1) == {"ONE PIECE"}
        finally:
            await db.disconnect()
    asyncio.run(scenario())
