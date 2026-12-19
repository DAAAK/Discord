from pathlib import Path

import discord
from PIL import Image, ImageDraw

from .avatar import download_avatar
from .drawing import MUTED, draw_centered, fit_text, paste_circle, wrap_text
from .paths import ASSETS_PATH
from .storage import save_temp_png

CARDS_PATH = ASSETS_PATH / "crapule" / "cartes"

# Position du titre « BIENVENUE » / « AU REVOIR » déjà imprimé sur chaque carte (1500 × 600) :
# (gauche, haut, droite, bas), mesurée sur les images.
TITLE_BOX = {True: (305, 164, 759, 213), False: (301, 163, 728, 213)}
AVATAR_SIZE, AVATAR_GAP = 210, 30  # avatar juste à gauche du titre


def _layout(joining: bool) -> tuple[int, int, int, int]:
    """Avatar à gauche du titre, centré sur lui ; retourne (avatar_x, avatar_y, centre du texte, largeur)."""
    left, top, right, bottom = TITLE_BOX[joining]
    avatar_x = left - AVATAR_GAP - AVATAR_SIZE
    avatar_y = (top + bottom) // 2 - AVATAR_SIZE // 2

    return avatar_x, avatar_y, (avatar_x + right) // 2, right - avatar_x


async def generate_welcome_card(member: discord.Member, joining: bool, message: str) -> Path:
    """Carte d'arrivée / de départ : la carte du robot + l'avatar, le pseudo et `message` dessous."""
    card = CARDS_PATH / ("bienvenue.png" if joining else "au_revoir.png")
    canvas = Image.open(card).convert("RGBA")
    draw = ImageDraw.Draw(canvas)

    try:
        avatar = await download_avatar(member)
    except Exception:
        avatar = None

    avatar_x, avatar_y, center, width = _layout(joining)
    paste_circle(canvas, avatar, avatar_x, avatar_y, AVATAR_SIZE, outline=6)

    # Pseudo puis phrase, centrés sous l'ensemble avatar + titre
    text_y = avatar_y + AVATAR_SIZE + 55
    font, name = fit_text(draw, member.display_name, 62, width, bold=True)
    draw_centered(draw, name, center, text_y, font)

    # Phrase longue : sur deux lignes plutôt que coupée
    font, lines = wrap_text(draw, message, 34, width)
    for index, line in enumerate(lines):
        draw_centered(draw, line, center, text_y + 95 + index * (font.size + 8), font, fill=MUTED)

    return save_temp_png(canvas, member.id)
