import asyncio

from PIL import Image

from services.images import levelup_card as card


class Member:
    id = 123456789


def test_levelup_card_is_generated(monkeypatch):
    async def avatar(_):
        return Image.new("RGBA", (64, 64), (200, 30, 30, 255))

    monkeypatch.setattr(card, "download_avatar", avatar)

    for language, roles, level in (("fr", ["Shérif"], 12), ("en", [], 100)):
        path = asyncio.run(card.generate_levelup_card(Member(), "𝓓𝓪𝓴 🤠", level, 90, 250, roles, language))
        try:
            assert Image.open(path).size == (card.WIDTH, card.HEIGHT)
        finally:
            path.unlink()


def test_failed_avatar_download_still_gives_a_card(monkeypatch):
    async def broken(_):
        raise OSError("Discord ne répond pas")

    monkeypatch.setattr(card, "download_avatar", broken)
    path = asyncio.run(card.generate_levelup_card(Member(), "Dak", 1, 0, 30))
    assert path.exists()
    path.unlink()
