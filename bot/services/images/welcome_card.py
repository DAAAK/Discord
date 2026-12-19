from pathlib import Path

import discord
from PIL import Image, ImageDraw, ImageOps

from .avatar import download_avatar
from .fonts import get_font
from .paths import ASSETS_PATH
from .rank_card import paste_avatar
from .storage import save_temp_png

WIDTH, HEIGHT = 1000, 420
TEXT_COLOR = (32, 34, 37)


def _fit_text(draw: ImageDraw.ImageDraw, text: str, size: int, max_width: int, bold: bool):
    """Réduit la police (jusqu'aux 2/3), puis tronque avec « … » : un pseudo très long reste lisible."""
    minimum = size * 2 // 3

    while size > minimum and draw.textlength(text, font=get_font(size, bold=bold)) > max_width:
        size -= 2

    font = get_font(size, bold=bold)

    while len(text) > 1 and draw.textlength(text, font=font) > max_width:
        text = text[:-2] + "…"

    return font, text


async def generate_welcome_card(member: discord.Member, joining: bool) -> Path:
    """Carte d'arrivée (join.png) ou de départ (leave.png) : avatar + pseudo + serveur."""
    background = Image.open(ASSETS_PATH / ("join.png" if joining else "leave.png")).convert("RGBA")
    canvas = ImageOps.fit(background, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS)

    # Bandeau clair à gauche, là où l'image est vide, pour que le texte reste lisible
    panel = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(panel).rounded_rectangle((30, 40, 560, HEIGHT - 40), radius=28, fill=(255, 255, 255, 190))
    canvas = Image.alpha_composite(canvas, panel)
    draw = ImageDraw.Draw(canvas)

    avatar_size = 170
    avatar = await download_avatar(member)
    paste_avatar(canvas, draw, avatar, 60, (HEIGHT - avatar_size) // 2, avatar_size)

    text_x, max_width = 60 + avatar_size + 30, 560 - (60 + avatar_size + 30) - 20
    title = "BIENVENUE" if joining else "AU REVOIR"

    draw.text((text_x, 125), title, font=get_font(22, bold=True), fill=(88, 101, 242))
    font, name = _fit_text(draw, member.display_name, 40, max_width, bold=True)
    draw.text((text_x, 160), name, font=font, fill=TEXT_COLOR)

    subtitle = f"sur {member.guild.name}" if joining else f"a quitté {member.guild.name}"
    font, subtitle = _fit_text(draw, subtitle, 22, max_width, bold=False)
    draw.text((text_x, 220), subtitle, font=font, fill=(79, 84, 92))

    if joining and member.guild.member_count:
        draw.text((text_x, 260), f"Membre n°{member.guild.member_count}", font=get_font(20), fill=(116, 127, 141))

    return save_temp_png(canvas, member.id)
