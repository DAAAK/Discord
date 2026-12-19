"""Carte de passage de niveau, même style « far west » que l'affiche /profile."""
from pathlib import Path

from PIL import Image, ImageDraw

from services.i18n import t
from .avatar import download_avatar
from .drawing import fit_text
from .fonts import get_font, get_western_font
from .glyphs import printable
from .profile_card.paper import BROWN, DARK, RED, aged_paper, draw_frame, sepia_photo
from .robot import ROBOTS_PATH
from .storage import save_temp_png

WIDTH, HEIGHT = 1100, 420
PHOTO_X, PHOTO_Y, PHOTO_SIZE = 70, 85, 250
TEXT_X, TEXT_RIGHT = 365, 770  # le texte s'arrête avant le robot
BAR_Y, BAR_HEIGHT = 318, 26
ROBOT_HEIGHT = 250
ROBOT_RIGHT, ROBOT_BOTTOM = 50, 38  # marges du robot dans le cadre


def _robot() -> Image.Image:
    image = Image.open(ROBOTS_PATH / "xp_panneau.png").convert("RGBA")
    return image.resize((round(image.width * ROBOT_HEIGHT / image.height), ROBOT_HEIGHT), Image.Resampling.LANCZOS)


def _bar(draw: ImageDraw.ImageDraw, progress: float) -> None:
    """Barre de progression vers le niveau suivant : bois sombre, remplissage rouge du poncho."""
    x0, x1 = TEXT_X, TEXT_RIGHT
    draw.rounded_rectangle((x0, BAR_Y, x1, BAR_Y + BAR_HEIGHT), radius=BAR_HEIGHT // 2, fill=(222, 196, 146),
                           outline=DARK, width=4)
    if progress > 0:
        end = x0 + 5 + max(BAR_HEIGHT - 10, round(progress * (x1 - x0 - 10)))
        draw.rounded_rectangle((x0 + 5, BAR_Y + 5, end, BAR_Y + BAR_HEIGHT - 5), radius=(BAR_HEIGHT - 10) // 2, fill=RED)


async def generate_levelup_card(user, display_name: str, level: int, current_xp: int, next_level_xp: int,
                                roles: list[str] | None = None, language: str = "fr") -> Path:
    canvas = aged_paper(WIDTH, HEIGHT, user.id + level)
    draw = ImageDraw.Draw(canvas)
    draw_frame(draw, WIDTH, HEIGHT)

    try:
        avatar = await download_avatar(user)
    except Exception:
        avatar = None

    draw.rectangle((PHOTO_X - 10, PHOTO_Y - 10, PHOTO_X + PHOTO_SIZE + 9, PHOTO_Y + PHOTO_SIZE + 9), fill=DARK)
    canvas.paste(sepia_photo(avatar, PHOTO_SIZE), (PHOTO_X, PHOTO_Y))

    draw.text((TEXT_X, 62), t(language, "levelup.card_title"), font=get_western_font(34), fill=BROWN)
    title, size = t(language, "levelup.card_level", level=level), 88
    while size > 50 and draw.textlength(title, font=get_western_font(size)) > TEXT_RIGHT - TEXT_X:
        size -= 4
    draw.text((TEXT_X - 4, 104 + (88 - size) // 2), title, font=get_western_font(size), fill=DARK)

    font, name = fit_text(draw, printable(display_name, True).upper(), 40, TEXT_RIGHT - TEXT_X, bold=True)
    draw.text((TEXT_X, 220), name, font=font, fill=DARK)

    if roles:
        font, line = fit_text(draw, t(language, "levelup.card_roles", roles=", ".join(roles)), 22,
                              TEXT_RIGHT - TEXT_X, bold=True)
        draw.text((TEXT_X, 272), line, font=font, fill=RED)

    progress = max(0.0, min(1.0, current_xp / next_level_xp)) if next_level_xp else 0.0
    _bar(draw, progress)
    remaining = f"{max(0, next_level_xp - current_xp):,}".replace(",", " ")
    draw.text((TEXT_X, BAR_Y + BAR_HEIGHT + 10), t(language, "levelup.card_next", level=level + 1, xp=remaining),
              font=get_font(20), fill=BROWN)

    robot = _robot()
    canvas.alpha_composite(robot, (WIDTH - robot.width - ROBOT_RIGHT, HEIGHT - robot.height - ROBOT_BOTTOM))

    return save_temp_png(canvas, user.id)
