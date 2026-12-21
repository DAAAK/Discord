import asyncio
from types import SimpleNamespace

import pytest

import config
from bot_api.server import build_app
from services.clips import upload
from services.clips.errors import ClipError
from tests.test_clips import Channel, fake_bot

aiohttp_test = pytest.importorskip("aiohttp.test_utils")
MEMBER = SimpleNamespace(id=42, mention="<@42>")


def guild_with(channel, limit=10_485_760):
    return SimpleNamespace(id=1, me=None, filesize_limit=limit, get_channel=lambda _id: channel,
                           get_member=lambda _id: MEMBER)


def run_upload(monkeypatch, bot, size, title="1v4", game="Valorant", channel=None):
    channel = channel or Channel()
    cuts = []

    async def fake_cut(video, start, seconds, limit):
        cuts.append((video, start, seconds, limit))
        return "/tmp/smaller.mp4"

    removed = []
    monkeypatch.setattr(upload, "cut", fake_cut)
    monkeypatch.setattr(upload.os, "remove", removed.append)
    monkeypatch.setattr(upload.discord, "File", lambda path, name: (path, name))
    message = asyncio.run(upload.post_upload(bot, guild_with(channel), MEMBER, "/tmp/in.mp4", size, 20.4, title, game))
    return message, channel, cuts, removed


def test_caption_uses_the_game_when_medal_has_no_title():
    assert upload.caption("fr", MEMBER, 20.4, "1v4", "Valorant") == "🎬 **1v4** • **Valorant** • clip de <@42> (20 s)"
    assert upload.caption("fr", MEMBER, 20, "", "Valorant") == "🎬 **Valorant** • clip de <@42> (20 s)"
    assert upload.caption("fr", MEMBER, 20, "", "") == "🎬 **Clip** • clip de <@42> (20 s)"


def test_small_clip_is_posted_as_is(monkeypatch):
    bot, recorded = fake_bot(posted_today=50)  # pas de limite par jour pour l'envoi automatique
    message, channel, cuts, removed = run_upload(monkeypatch, bot, size=5_000_000)
    assert cuts == [] and removed == []
    assert channel.sent == ["🎬 **1v4** • **Valorant** • clip de <@42> (20 s)"]
    assert recorded == [(1, 42, "medal:auto", 99)] and message.id == 99


def test_too_heavy_clip_is_recompressed_for_the_server(monkeypatch):
    bot, _ = fake_bot()
    _, _, cuts, removed = run_upload(monkeypatch, bot, size=30_000_000)
    assert cuts == [("/tmp/in.mp4", 0, 20.4, 10_485_760)]
    assert removed == ["/tmp/smaller.mp4"]  # la vidéo reçue, elle, est supprimée par la route


def test_no_clips_channel_is_refused(monkeypatch):
    bot, recorded = fake_bot(channel_id=None)
    with pytest.raises(ClipError) as refused:
        asyncio.run(upload.post_upload(bot, guild_with(None), MEMBER, "/tmp/in.mp4", 10, 20))
    assert refused.value.key == "clip.no_channel" and recorded == []


def test_upload_route_streams_the_video_and_posts_it(monkeypatch):
    monkeypatch.setattr(config, "BOT_API_TOKEN", "secret")
    received = []

    async def fake_post(bot, guild, member, path, size, seconds, title, game):
        with open(path, "rb") as file:
            received.append((guild.id, member.id, file.read(), size, seconds, title, game))
        return SimpleNamespace(jump_url="https://discord.com/channels/1/2/99", channel=SimpleNamespace(name="clips"))

    monkeypatch.setattr("bot_api.clips.post_upload", fake_post)
    guild = guild_with(Channel())
    bot = SimpleNamespace(get_guild=lambda _id: guild)

    async def call(query):
        client = aiohttp_test.TestClient(aiohttp_test.TestServer(build_app(bot)))
        await client.start_server()
        try:
            response = await client.post(f"/clips/upload?{query}", data=b"video",
                                         headers={"Authorization": "Bearer secret"})
            return response.status, await response.json()
        finally:
            await client.close()

    assert asyncio.run(call("guild=1&user=42&seconds=20&title=1v4&game=Valorant")) == (
        200, {"url": "https://discord.com/channels/1/2/99", "channel": "clips"})
    assert received == [(1, 42, b"video", 5, 20.0, "1v4", "Valorant")]
    assert asyncio.run(call("guild=1&user=42"))[0] == 400
