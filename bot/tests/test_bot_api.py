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


def test_reset_route_checks_its_input_and_resets(monkeypatch):
    monkeypatch.setattr(config, "BOT_API_TOKEN", "secret")
    calls = []

    async def reset_economy(guild_id, user_id):
        calls.append((guild_id, user_id))
        return 3

    guild = SimpleNamespace(id=7)
    bot = SimpleNamespace(**{**vars(_fake_bot()), "get_guild": lambda gid: guild if gid == 7 else None},
                          database=SimpleNamespace(reset_economy=reset_economy))

    async def post(path, body):
        client = aiohttp_test.TestClient(aiohttp_test.TestServer(build_app(bot)))
        await client.start_server()
        try:
            response = await client.post(path, json=body, headers={"Authorization": "Bearer secret"})
            return response.status, await response.json()
        finally:
            await client.close()

    assert asyncio.run(post("/reset/magie", {"guild": "7"}))[0] == 400
    assert asyncio.run(post("/reset/economy", {}))[0] == 400
    assert asyncio.run(post("/reset/economy", {"guild": "8"}))[0] == 404
    assert asyncio.run(post("/reset/economy", {"guild": "7", "user": "42"})) == (200, {"count": 3})
    assert asyncio.run(post("/reset/economy", {"guild": "7"})) == (200, {"count": 3})
    assert calls == [(7, 42), (7, None)]
