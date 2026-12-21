import asyncio
from types import SimpleNamespace

import pytest

from services.clips import encode, post
from services.clips.errors import ClipError
from services.clips.medal import MedalClip, clock, parse_time

OPTIONS = {"maxSeconds": 60, "dailyLimit": 2}


def test_times_are_read_like_a_human_writes_them():
    assert parse_time("12") == 12 and parse_time("0:12") == 12 and parse_time("1:05:30") == 3930
    assert parse_time("12,5") == 12.5 and parse_time(7) == 7
    for wrong in ("", "abc", "1:2:3:4", "-3"):
        with pytest.raises(ClipError):
            parse_time(wrong)
    assert clock(62.4) == "1:02" and clock(3930) == "1:05:30"


def test_bitrate_and_size_follow_the_discord_limit():
    assert encode.video_kbps(10, 10_000_000) == 6704  # 10 Mo pour 10 s : on reste en 1080p
    command = encode.ffmpeg_command("https://cdn/x.mp4", 3, 8, 1200, "/tmp/out.mp4")
    assert command[command.index("-ss") + 1] == "3.00" and command[command.index("-t") + 1] == "8.00"
    assert command[command.index("-vf") + 1] == "scale=-2:'min(480,ih)'"  # débit faible : 480p
    with pytest.raises(ClipError) as refused:  # 5 minutes dans 10 Mo : illisible, refusé tout de suite
        asyncio.run(encode.cut("https://cdn/x.mp4", 0, 300, 10_000_000))
    assert refused.value.key == "clip.too_big"


class Channel:
    mention, name = "#clips", "clips"

    def __init__(self):
        self.sent = []

    def permissions_for(self, _member):
        return SimpleNamespace(send_messages=True, attach_files=True)

    async def send(self, text, file, allowed_mentions):
        self.sent.append(text)
        return SimpleNamespace(id=99, channel=self, jump_url="https://discord.com/channels/1/2/99")


def fake_bot(posted_today=0, channel_id=5):
    recorded = []

    async def enabled(*_):
        return True

    async def options(*_):
        return OPTIONS

    async def channel_for(*_):
        return channel_id

    async def language(*_):
        return "fr"

    async def clips_today(*_):
        return posted_today

    async def record_clip(*args):
        recorded.append(args)

    settings = SimpleNamespace(is_enabled=enabled, options=options, channel_for=channel_for, language=language)
    database = SimpleNamespace(clips_today=clips_today, record_clip=record_clip)
    return SimpleNamespace(guild_settings=settings, database=database), recorded


def run_post(monkeypatch, bot, start="0:02", end="0:10", channel=None):
    channel = channel or Channel()
    guild = SimpleNamespace(id=1, me=None, filesize_limit=10_485_760, get_channel=lambda _id: channel)
    member = SimpleNamespace(id=42, mention="<@42>")
    monkeypatch.setattr(post, "resolve", lambda url: MedalClip(url, "Clutch", 13, "https://cdn/x.mp4"))

    async def fake_cut(video, start, seconds, limit):
        cuts.append((video, start, seconds, limit))
        return "/tmp/clip.mp4"

    cuts = []
    monkeypatch.setattr(post, "cut", fake_cut)
    monkeypatch.setattr(post.os, "remove", lambda _path: None)
    monkeypatch.setattr(post.discord, "File", lambda path, name: (path, name))
    message = asyncio.run(post.post_clip(bot, guild, member, "https://medal.tv/games/v/clips/a", start, end, "1v4"))
    return message, channel, cuts


def test_clip_is_cut_and_posted_in_the_clips_channel(monkeypatch):
    bot, recorded = fake_bot()
    message, channel, cuts = run_post(monkeypatch, bot)
    assert cuts == [("https://cdn/x.mp4", 2, 8, 10_485_760)]
    assert channel.sent[0].startswith("🎬 **1v4** • clip de <@42> (8 s)")
    assert recorded == [(1, 42, "https://medal.tv/games/v/clips/a", 99)] and message.id == 99


@pytest.mark.parametrize("bot_args, start, end, key", [
    ({"posted_today": 2}, "0", "5", "clip.limit"),
    ({"channel_id": None}, "0", "5", "clip.no_channel"),
    ({}, "0:10", "0:05", "clip.end_before_start"),
    ({}, "0", "1:30", "clip.too_long"),
    ({}, "0", "0:20", "clip.bad_range"),  # le clip fait 13 s
])
def test_refusals_are_explained(monkeypatch, bot_args, start, end, key):
    bot, recorded = fake_bot(**bot_args)
    channel = Channel()
    with pytest.raises(ClipError) as refused:
        run_post(monkeypatch, bot, start, end, None if bot_args.get("channel_id", 5) else channel)
    assert refused.value.key == key and recorded == []
