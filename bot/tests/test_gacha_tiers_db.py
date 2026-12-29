"""Paliers de collection en base (JETABLE) : collectionneurs, n°1 de chaque anime, prime une fois, persos libres."""
import asyncio
import os

import pytest

from cogs.gacha.anilist import Character
from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")


def test_collectors_leaders_tiers_and_free_characters():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            async with db.pool.acquire() as connection:
                await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            await db.prepare_schema(None)
            for character, user, anime in [(40, 1, "ONE PIECE"), (62, 1, "ONE PIECE"), (17, 2, "Naruto"),
                                           (305, 2, "ONE PIECE")]:
                card = {"id": character, "name": str(character), "anime": anime, "image": None, "rarity": "rare",
                        "rank": character}
                assert await db.claim_gacha_card(9, user, card)

            assert await db.gacha_anime_count(9, 1, "one piece") == 2
            assert await db.gacha_anime_collectors(9, "One Piece") == [(1, 2), (2, 1)]
            assert await db.gacha_anime_leaders(9, 1) == {"ONE PIECE": (1, 2), "Naruto": (2, 1)}
            assert await db.gacha_anime_leaders(9, 2) == {"ONE PIECE": (1, 2)}
            assert await db.gacha_server_animes(9) == [("ONE PIECE", 3), ("Naruto", 1)]

            assert await db.record_gacha_tier(9, 1, "ONE PIECE", "bronze") is True
            assert await db.record_gacha_tier(9, 1, "ONE PIECE", "bronze") is False
            assert await db.gacha_tiers_reached(9, 1) == {("ONE PIECE", "bronze")}

            await db.save_ranking(1, [Character(40, "Luffy", "ONE PIECE", None, None),
                                      Character(41, "Nami", "ONE PIECE", "img", "url"),
                                      Character(42, "Kakashi", "Naruto", None, None)])
            free = await db.free_anime_characters(9, ["One Piece"], 1, 3)
            assert [(row["characterid"], row["rank"], row["image"]) for row in free] == [(41, 2, "img")]
            assert await db.free_anime_characters(9, ["ONE PIECE"], 3, 10) == []

            await db.reset_gacha(9)
            assert await db.gacha_tiers_reached(9, 1) == set()
        finally:
            await db.disconnect()

    asyncio.run(scenario())
