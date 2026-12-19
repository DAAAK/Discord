import asyncio
from types import SimpleNamespace

import pytest

import config
from bot_api.server import build_app

aiohttp_test = pytest.importorskip("aiohttp.test_utils")


def _fake_bot():
    guild = SimpleNamespace(member_count=12)
    return SimpleNamespace(
        latency=0.042, guilds=[guild, guild], voice_clients=[], started_at=None,
        is_ready=lambda: True, is_closed=lambda: False, get_guild=lambda _id: None,
    )


async def _call(path: str, token: str | None):
    client = aiohttp_test.TestClient(aiohttp_test.TestServer(build_app(_fake_bot())))
    await client.start_server()
    try:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = await client.get(path, headers=headers)
        return response.status, await response.json()
    finally:
        await client.close()


def test_api_requires_the_token(monkeypatch):
    monkeypatch.setattr(config, "BOT_API_TOKEN", "secret")

    assert asyncio.run(_call("/health", None))[0] == 401
    assert asyncio.run(_call("/health", "wrong"))[0] == 401


def test_health_reports_bot_status(monkeypatch):
    monkeypatch.setattr(config, "BOT_API_TOKEN", "secret")
    status, body = asyncio.run(_call("/health", "secret"))

    assert status == 200
    assert body["online"] is True
    assert body["latencyMs"] == 42
    assert body["guilds"] == 2 and body["members"] == 24


def test_preview_errors_are_clean(monkeypatch):
    monkeypatch.setattr(config, "BOT_API_TOKEN", "secret")

    assert asyncio.run(_call("/preview/welcome", "secret"))[0] == 400
    assert asyncio.run(_call("/preview/welcome?guild=1&user=2", "secret"))[0] == 404
    assert asyncio.run(_call("/music/search?q=", "secret"))[0] == 400
