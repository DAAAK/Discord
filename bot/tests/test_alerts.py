import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from database.repositories.bot_runs import StartReport
from services.alerts import OwnerAlerts, startup_message


def test_clean_start_sends_nothing():
    assert startup_message(StartReport(run_id=1, recent_starts=1)) is None


def test_crash_and_restart_loop_are_reported():
    crashed = datetime(2026, 12, 19, 2, 30, tzinfo=timezone.utc)
    message = startup_message(StartReport(run_id=5, recent_starts=4, crashed_at=crashed, last_error="boom"))

    assert "4 démarrages" in message
    assert "arrêté brutalement" in message
    assert "boom" in message


def test_same_error_is_sent_once_per_cooldown():
    sent, recorded = [], []

    async def record_run_error(run_id, text):
        recorded.append(run_id)

    bot = SimpleNamespace(database=SimpleNamespace(record_run_error=record_run_error))
    alerts = OwnerAlerts(bot)
    alerts.run_id = 3

    async def fake_send(content=None, **kwargs):
        sent.append(content)
        return True

    alerts.send = fake_send

    async def scenario():
        for _ in range(3):
            await alerts.error("/rank", ValueError("oups"))
        await alerts.error("/rank", KeyError("autre"))

    asyncio.run(scenario())

    assert len(sent) == 2  # 1 par erreur différente
    assert recorded == [3, 3, 3, 3]  # mais toutes gardées pour le rapport de crash
