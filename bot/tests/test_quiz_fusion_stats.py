from datetime import datetime, timezone
from types import SimpleNamespace

from PIL import Image

from cogs.blindtest.answers import is_correct
from cogs.gacha.fusion import FUSIBLE, upgrade
from cogs.gacha.quiz_image import name_answers, pixelated
from cogs.gacha.rarity import BY_KEY
from cogs.stats.cog import voice_members
from cogs.stats.counter import ActivityCounter


def test_quiz_accepts_first_name_last_name_or_full_name():
    answers = name_answers("Monkey D. Luffy")
    for guess in ("luffy", "Monkey D Luffy", "monkey luffy", "luffi"):
        assert is_correct(guess, answers), guess
    assert not is_correct("zoro", answers)
    assert not is_correct("d", answers)
    assert is_correct("ai", name_answers("Ai Hoshino"))
    assert not is_correct("de", name_answers("Marco de la Cruz"))  # particule seule : non


def test_pixelated_picture_keeps_the_ratio():
    file = pixelated(Image.new("RGB", (230, 345), "red"), 6)
    with Image.open(file.fp) as picture:
        assert picture.size == (320, 480)


def test_fusion_goes_one_rarity_up_and_mythic_cannot_fuse():
    assert upgrade(BY_KEY["common"]).key == "rare"
    assert upgrade(BY_KEY["legendary"]).key == "mythic"
    assert "mythic" not in {rarity.key for rarity in FUSIBLE}


def test_counter_groups_by_hour_and_survives_a_failed_write():
    counter = ActivityCounter()
    at = datetime(2026, 12, 1, 20, 15, tzinfo=timezone.utc)
    counter.add(1, "messages", when=at)
    counter.add(1, "messages", when=at.replace(minute=59))
    counter.add(1, "voice", 3, when=at)
    counter.add(2, "joins", when=at.replace(hour=21))

    rows = counter.take()
    assert sorted(rows) == [(1, at.replace(minute=0), 2, 3, 0, 0), (2, at.replace(hour=21, minute=0), 0, 0, 1, 0)]
    assert counter.take() == []
    counter.put_back(rows)
    assert sorted(counter.take()) == sorted(rows)


def test_voice_minutes_skip_bots_and_afk():
    human, bot = SimpleNamespace(bot=False), SimpleNamespace(bot=True)
    afk = SimpleNamespace(id=9, members=[human])
    guild = SimpleNamespace(afk_channel=afk, voice_channels=[SimpleNamespace(id=1, members=[human, human, bot]), afk],
                            stage_channels=[])
    assert voice_members(guild) == 2


def test_picture_arriving_in_several_chunks_is_read_whole():
    import asyncio
    from io import BytesIO

    from cogs.gacha.quiz_image import _read_all

    buffer = BytesIO()
    Image.new("RGB", (230, 345), "blue").save(buffer, "PNG")
    data = buffer.getvalue()

    class Content:
        async def iter_chunked(self, size):
            for start in range(0, len(data), 1000):  # comme sur le réseau : par morceaux
                yield data[start:start + 1000]

    whole = asyncio.run(_read_all(SimpleNamespace(content=Content())))
    assert whole == data
    assert Image.open(BytesIO(whole)).convert("RGB").size == (230, 345)
