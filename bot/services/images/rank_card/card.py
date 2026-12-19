from pathlib import Path

import discord
from PIL import Image, ImageDraw

from ..avatar import download_avatar
from ..drawing import INK, MUTED, draw_centered, fit_text, paste_circle
from ..fonts import get_font
from ..robot import paste_robot
from ..storage import save_temp_png
from .avatar import draw_status
from services.i18n import t

WIDTH, HEIGHT = 1000, 400
AVATAR_X, AVATAR_Y, AVATAR_SIZE = 50, 45, 190
BAR_X0, BAR_Y0, BAR_X1, BAR_Y1 = 330, 300, 950, 340
ROBOT_HEIGHT = 215
FILL, TRACK = (200, 46, 58), (236, 237, 240)  # rouge du poncho


def _draw_bar(draw: ImageDraw.ImageDraw, progress: float) -> int:
    """Barre d'XP ; retourne l'abscisse de la fin de la partie remplie."""
    radius, inset = (BAR_Y1 - BAR_Y0) // 2, 5
    draw.rounded_rectangle((BAR_X0, BAR_Y0, BAR_X1, BAR_Y1), radius=radius, fill=TRACK, outline=INK, width=4)

    end = round(BAR_X0 + progress * (BAR_X1 - BAR_X0))
    inner_end = min(max(end, BAR_X0 + 2 * (radius - inset)), BAR_X1 - inset)

    if progress > 0:
        draw.rounded_rectangle(
            (BAR_X0 + inset, BAR_Y0 + inset, inner_end, BAR_Y1 - inset), radius=radius - inset, fill=FILL
        )

    return end


async def generate_rank_card(user, display_name: str, status: discord.Status, level: int, rank: int,
                             current_xp: int, next_level_xp: int, language: str = "fr") -> Path:
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), "white")
    draw = ImageDraw.Draw(canvas)

    # Avatar, puis pseudo et rang en dessous
    try:
        avatar = await download_avatar(user)
    except Exception:
        avatar = None

    paste_circle(canvas, avatar, AVATAR_X, AVATAR_Y, AVATAR_SIZE)
    draw_status(draw, status, AVATAR_X, AVATAR_Y, AVATAR_SIZE)

    center = AVATAR_X + AVATAR_SIZE // 2
    font, name = fit_text(draw, display_name, 34, 260, bold=True)
    draw_centered(draw, name, center, AVATAR_Y + AVATAR_SIZE + 22, font)
    draw_centered(draw, t(language, "card.rank", rank=rank), center, AVATAR_Y + AVATAR_SIZE + 70, get_font(28), fill=MUTED)

    draw.text((BAR_X0, 40), t(language, "card.level", level=level), font=get_font(64, bold=True), fill=INK)

    # Barre d'XP + le robot qui pointe exactement la fin de la progression
    progress = max(0.0, min(1.0, current_xp / next_level_xp)) if next_level_xp else 0.0
    end = _draw_bar(draw, progress)

    pose = "xp_pointe_gauche_bas" if progress < 0.5 else "xp_pointe_droite_bas"
    paste_robot(canvas, pose, ROBOT_HEIGHT, end, BAR_Y0 - 3)

    small = get_font(24)
    draw.text((BAR_X0, BAR_Y1 + 14), t(language, "card.remaining", xp=f"{max(0, next_level_xp - current_xp):,}".replace(",", " ")), font=small, fill=MUTED)
    draw.text((BAR_X1, BAR_Y1 + 14), f"{current_xp:,} / {next_level_xp:,} XP".replace(",", " "),
              font=get_font(24, bold=True), fill=INK, anchor="ra")

    return save_temp_png(canvas, user.id)
