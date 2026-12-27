from datetime import datetime, timezone
from types import SimpleNamespace

from PIL import Image

from cogs.games.quiz.fuzzy import is_right as is_correct
from cogs.gacha.fusion import FUSIBLE, upgrade
from cogs.games.quiz.obscure import blurred, pixelated
from cogs.games.quiz.picture import name_answers
from cogs.gacha.rarity import BY_KEY
from cogs.stats.cog import voice_members
from cogs.stats.counter import ActivityCounter


def test_quiz_accepts_first_name_last_name_or_full_name():
    answers = name_answers("Monkey D. Luffy")
    for guess in ("luffy", "Monkey D Luffy", "monkey luffy", "Luffy D. Monkey"):
        assert is_correct(guess, answers), guess
    assert not is_correct("zoro", answers)
    assert not is_correct("lufy", answers) and not is_correct("monkey d lufy", answers)
    assert not is_correct("d", answers)
    assert is_correct("ai", name_answers("Ai Hoshino"))
    assert not is_correct("de", name_answers("Marco de la Cruz"))  # particule seule : non


def test_pixelated_picture_keeps_the_ratio():
    file = pixelated(Image.new("RGB", (230, 345), "red"), 6)
    with Image.open(file.fp) as picture:
        assert picture.size == (320, 480)
    with Image.open(blurred(Image.new("RGB", (230, 345), "red"), 6).fp) as picture:  # quiz en image floue
        assert picture.size == (320, 480)


def test_fusion_goes_one_rarity_up_and_mythic_cannot_fuse():
    assert upgrade(BY_KEY["common"]).key == "rare"
    assert upgrade(BY_KEY["legendary"]).key == "mythic"
    assert [rarity.key for rarity in FUSIBLE] == ["epic", "rare", "common"]  # pas de Légendaire → Mythique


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

    from cogs.games.quiz.picture import _read_all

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


def test_close_but_different_names_are_refused():
    light = name_answers("Light Yagami")
    assert not is_correct("yami", light)  # 2 lettres de moins
    assert not is_correct("yagmi", light)  # aucune faute acceptée
    assert is_correct("yagami", light) and is_correct("Light Yagami", light)
    assert not is_correct("zenos", name_answers("Genos"))  # une lettre différente : un autre nom
    assert not is_correct("naru", name_answers("Naruto Uzumaki"))
    assert not is_correct("naruot", name_answers("Naruto Uzumaki"))
    assert not is_correct("uzumako", name_answers("Naruto Uzumaki"))  # même sur un nom long
    assert is_correct("Uzumaki", name_answers("Naruto Uzumaki"))
    assert not is_correct("kenma kozme", name_answers("Kenma Kozume"))
    assert is_correct("KENMA KOZUME !", name_answers("Kenma Kozume"))  # casse et ponctuation ignorées
    assert not is_correct("len", name_answers("Ken Kaneki"))
