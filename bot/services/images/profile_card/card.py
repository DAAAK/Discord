import random
from pathlib import Path

from PIL import Image, ImageDraw

from services.i18n import t
from ..avatar import download_avatar
from ..drawing import draw_centered, fit_text
from ..glyphs import printable
from ..fonts import get_western_font
from ..storage import save_temp_png
from .paper import BROWN, DARK, aged_paper, bullet_holes, draw_frame, gilded, sepia_photo, stamp

WIDTH, HEIGHT = 800, 1180
PHOTO_SIZE, PHOTO_Y = 400, 300


def bounty(xp: int, level: int) -> int:
    """La prime grimpe avec l'XP et le niveau (arrondie à 50 $, minimum 500 $)."""
    return round((500 + xp * 10 + level * 1000) / 50) * 50


def format_bounty(amount: int, language: str) -> str:
    separator = "," if language == "en" else " "
    return t(language, "profile.amount", amount=f"{amount:,}".replace(",", separator))


def crime(language: str, seed: int) -> str:
    """Un crime au hasard, mais toujours le même pour un même membre sur un même serveur."""
    return random.Random(seed).choice(t(language, "profile.crimes").split("|"))


def _rule(draw: ImageDraw.ImageDraw, y: int) -> None:
    draw.line((90, y, WIDTH - 90, y), fill=DARK, width=4)
    draw.line((90, y + 9, WIDTH - 90, y + 9), fill=BROWN, width=2)


async def generate_profile_card(user, display_name: str, guild_id: int, xp: int, level: int, rank: int,
                               joined_at=None, language: str = "fr", custom_crime: str | None = None,
                               gold: bool = False) -> Path:
    seed = user.id ^ guild_id
    canvas = aged_paper(WIDTH, HEIGHT, seed)
    draw = ImageDraw.Draw(canvas)
    draw_frame(draw, WIDTH, HEIGHT)
    bullet_holes(canvas, seed)
    center = WIDTH // 2

    draw_centered(draw, "WANTED", center, 72, get_western_font(150), fill=DARK)
    draw_centered(draw, t(language, "profile.dead_or_alive"), center, 238, get_western_font(40), fill=BROWN)

    try:
        avatar = await download_avatar(user)
    except Exception:
        avatar = None

    photo_x = center - PHOTO_SIZE // 2
    draw.rectangle((photo_x - 12, PHOTO_Y - 12, photo_x + PHOTO_SIZE + 11, PHOTO_Y + PHOTO_SIZE + 11), fill=DARK)
    canvas.paste(sepia_photo(avatar, PHOTO_SIZE), (photo_x, PHOTO_Y))

    if rank == 1 and xp > 0:  # seul le n°1 du classement (pas un serveur sans XP)
        mark = stamp(t(language, "profile.public_enemy"), get_western_font(34), 14)
        canvas.alpha_composite(mark, (photo_x + PHOTO_SIZE - mark.width + 70, PHOTO_Y + PHOTO_SIZE - mark.height + 30))

    font, name = fit_text(draw, printable(display_name, True).upper(), 56, WIDTH - 160, bold=True)
    draw_centered(draw, name, center, PHOTO_Y + PHOTO_SIZE + 30, font, fill=DARK)

    font, reason = fit_text(draw, t(language, "profile.for", crime=custom_crime or crime(language, seed)), 26, WIDTH - 160, bold=False)
    draw_centered(draw, reason, center, PHOTO_Y + PHOTO_SIZE + 100, font, fill=BROWN)

    _rule(draw, 848)
    draw_centered(draw, t(language, "profile.reward"), center, 870, get_western_font(46), fill=BROWN)
    draw_centered(draw, format_bounty(bounty(xp, level), language), center, 925, get_western_font(96), fill=DARK)

    footer = t(language, "profile.footer", level=level, rank=rank)
    if joined_at is not None:
        footer += t(language, "profile.since", date=joined_at.strftime(t(language, "profile.date_format")))

    font, footer = fit_text(draw, footer, 22, WIDTH - 160, bold=False)
    draw_centered(draw, footer, center, HEIGHT - 100, font, fill=BROWN)

    return save_temp_png(gilded(canvas) if gold else canvas, user.id)
