import asyncio
import datetime

from PIL import Image

from services.i18n import t
from services.images.fonts import get_western_font
from services.images.profile_card import bounty, card


class Member:
    id = 123456789


def test_bounty_grows_with_xp_and_level():
    assert bounty(0, 0) == 500
    assert bounty(5230, 12) == 64800
    assert bounty(100, 1) < bounty(1000, 1) < bounty(1000, 5)
    assert bounty(123, 1) % 50 == 0


def test_bounty_formatting_follows_language():
    assert card.format_bounty(64800, "fr") == "64 800 $"
    assert card.format_bounty(64800, "en") == "$64,800"


def test_crime_is_stable_and_translated():
    for language in ("fr", "en"):
        assert card.crime(language, 42) == card.crime(language, 42)
        assert card.crime(language, 42) in t(language, "profile.crimes").split("|")

    assert len(t("fr", "profile.crimes").split("|")) == len(t("en", "profile.crimes").split("|"))


def test_western_font_is_bundled():
    assert get_western_font(40).getname()[0] == "Rye"


def test_poster_is_generated(monkeypatch):
    async def avatar(_):
        return Image.new("RGBA", (64, 64), (200, 30, 30, 255))

    monkeypatch.setattr(card, "download_avatar", avatar)

    for language, rank in (("fr", 1), ("en", 4)):
        path = asyncio.run(card.generate_profile_card(
            Member(), "𝓓𝓪𝓴 🤠", 42, 5230, 12, rank, datetime.datetime(2023, 3, 12), language
        ))
        try:
            assert Image.open(path).size == (card.WIDTH, card.HEIGHT)
        finally:
            path.unlink()
