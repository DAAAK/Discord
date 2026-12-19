from pathlib import Path

import discord
from PIL import Image, ImageDraw

from .avatar import download_avatar
from .drawing import MUTED, draw_centered, fit_text, paste_circle
from .paths import ASSETS_PATH
from .storage import save_temp_png

CARDS_PATH = ASSETS_PATH / "crapule" / "cartes"

# Zone libre sous « BIENVENUE » / « AU REVOIR » (cartes de 1500 × 600), centrée sous le titre
CENTER_X = {True: 532, False: 515}
AVATAR_Y, AVATAR_SIZE = 245, 200
TEXT_WIDTH = 600


async def generate_welcome_card(member: discord.Member, joining: bool) -> Path:
    """Carte d'arrivée / de départ : la carte du robot + l'avatar, le pseudo et un message dessous."""
    card = CARDS_PATH / ("bienvenue.png" if joining else "au_revoir.png")
    canvas = Image.open(card).convert("RGBA")
    draw = ImageDraw.Draw(canvas)

    try:
        avatar = await download_avatar(member)
    except Exception:
        avatar = None

    paste_circle(canvas, avatar, CENTER_X[joining] - AVATAR_SIZE // 2, AVATAR_Y, AVATAR_SIZE, outline=6)

    font, name = fit_text(draw, member.display_name, 52, TEXT_WIDTH, bold=True)
    draw_centered(draw, name, CENTER_X[joining], AVATAR_Y + AVATAR_SIZE + 22, font)

    guild = member.guild
    if joining:
        message = f"Membre n°{guild.member_count} • {guild.name}" if guild.member_count else guild.name
    else:
        message = f"a quitté {guild.name}"

    font, message = fit_text(draw, message, 30, TEXT_WIDTH - 80, bold=False)
    draw_centered(draw, message, CENTER_X[joining], AVATAR_Y + AVATAR_SIZE + 90, font, fill=MUTED)

    return save_temp_png(canvas, member.id)
