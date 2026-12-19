import asyncio
from pathlib import Path

import discord
from PIL import Image, ImageDraw

from .avatar import download_avatar
from .drawing import INK, MUTED, draw_centered, fit_text, paste_circle
from .fonts import get_font
from services.i18n import t
from .robot import paste_robot
from .storage import save_temp_png

WIDTH, TOP, ROW_HEIGHT, ROW_GAP = 1200, 150, 72, 12
ROW_X0, ROW_X1 = 280, 920
ROBOT_HEIGHT = 230
PODIUM = {1: (255, 232, 160), 2: (226, 230, 236), 3: (240, 214, 190)}  # or, argent, bronze


async def _avatar(member: discord.Member):
    try:
        return await download_avatar(member)
    except Exception:
        return None


def _row(canvas, draw, index: int, member, level: int, xp: int, avatar, language: str) -> int:
    """Dessine une ligne du classement ; retourne son centre vertical."""
    y = TOP + index * (ROW_HEIGHT + ROW_GAP)
    center = y + ROW_HEIGHT // 2
    position = index + 1

    draw.rounded_rectangle((ROW_X0, y, ROW_X1, y + ROW_HEIGHT), radius=18,
                           fill=PODIUM.get(position, "white"), outline=INK, width=3)
    draw.text((ROW_X0 + 22, center), f"#{position}", font=get_font(32, bold=True), fill=INK, anchor="lm")
    paste_circle(canvas, avatar, ROW_X0 + 108, center - 26, 52, outline=3)

    font, name = fit_text(draw, member.display_name, 30, 290, bold=True)
    draw.text((ROW_X0 + 178, center), name, font=font, fill=INK, anchor="lm")
    draw.text((ROW_X1 - 22, center - 2), t(language, "card.level_abbr", level=level), font=get_font(28, bold=True), fill=INK, anchor="rb")
    draw.text((ROW_X1 - 22, center + 4), f"{xp:,} XP".replace(",", " "), font=get_font(20), fill=MUTED, anchor="rt")

    return center


async def generate_leaderboard_card(
    guild: discord.Guild, entries: list[tuple[discord.Member, int, int]], language: str = "fr"
) -> Path:
    """Classement (10 max) : le robot qui trinque pointe le premier, celui qui rigole le dernier."""
    count = len(entries)
    height = max(TOP + count * (ROW_HEIGHT + ROW_GAP) + 70, 400)
    canvas = Image.new("RGBA", (WIDTH, height), "white")
    draw = ImageDraw.Draw(canvas)

    draw_centered(draw, t(language, "card.leaderboard"), WIDTH // 2, 28, get_font(64, bold=True))
    font, server = fit_text(draw, guild.name, 28, 560, bold=False)
    draw_centered(draw, server, WIDTH // 2, 102, font, fill=MUTED)

    avatars = await asyncio.gather(*(_avatar(member) for member, _, _ in entries))
    centers = [_row(canvas, draw, i, *entry, avatars[i], language) for i, entry in enumerate(entries)]

    paste_robot(canvas, "leaderboard_top_droite", ROBOT_HEIGHT, ROW_X0 - 6, centers[0])
    if count > 1:
        paste_robot(canvas, "leaderboard_bottom_gauche", ROBOT_HEIGHT, ROW_X1 + 6, centers[-1])

    return save_temp_png(canvas, guild.id)
