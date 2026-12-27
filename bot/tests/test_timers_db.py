"""/claim et /timers (base PostgreSQL JETABLE) : tous les délais d'un membre lus d'un coup, sans rien réserver."""
import asyncio
import os

import pytest

from database import Database

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
GUILD = 882


def test_member_timers_show_what_comes_back_and_when():
    async def scenario():
        db = Database(URL)
        await db.connect()
        try:
            await db.prepare_schema(None)
            async with db.pool.acquire() as connection:
                for table in ("GachaClaims", "GachaRolls", "Wallets"):
                    await connection.execute(f"DELETE FROM {table} WHERE GuildId = $1", GUILD)
            fresh = await db.member_timers(GUILD, 1, 60, 120)
            assert fresh == {"used": 0, "roll_reset": None, "next_claim": None, "next_daily": None, "next_spin": None,
                             "tickets": 0, "spins": 0}

            await db.claim_gacha_roll(GUILD, 1, 60, 5)
            await db.claim_gacha_roll(GUILD, 1, 60, 5)
            await db.take_gacha_claim(GUILD, 1, 120)
            await db.claim_daily(GUILD, 1, 100, 10, 7)
            await db.take_spin(GUILD, 1)
            await db.add_gacha_tickets(GUILD, 1, 2)
            timers = await db.member_timers(GUILD, 1, 60, 120)
            assert timers["used"] == 2 and timers["tickets"] == 2 and timers["spins"] == 0
            assert all(timers[key] is not None for key in ("roll_reset", "next_claim", "next_daily", "next_spin"))
            assert (timers["next_claim"] - timers["roll_reset"]).total_seconds() == pytest.approx(3600, abs=5)
            assert await db.member_timers(GUILD, 1, 60, 120) == timers  # lire ne réserve rien
            assert (await db.member_timers(GUILD, 1, 0, 0))["next_claim"] is None  # sans délai : tout de suite
        finally:
            await db.disconnect()
    asyncio.run(scenario())
