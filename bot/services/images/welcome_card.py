from pathlib import Path

import discord
from PIL import Image, ImageDraw

from .avatar import download_avatar
from .drawing import INK, MUTED, draw_centered, fit_text, paste_circle
from .glyphs import printable
from .paths import ASSETS_PATH
from .fonts import get_font
from .storage import save_temp_png
from services.i18n import t

CARDS_PATH = ASSETS_PATH / "crapule" / "cartes"

# Position du titre « BIENVENUE » / « AU REVOIR » déjà imprimé sur chaque carte (1500 × 600) :
# (gauche, haut, droite, bas), mesurée sur les images.
TITLE_BOX = {True: (305, 164, 759, 213), False: (301, 163, 728, 213)}
AVATAR_SIZE, AVATAR_GAP = 210, 30  # avatar juste à gauche du titre
MESSAGE_RIGHT = 820  # la phrase s'arrête avant le robot


def _layout(joining: bool) -> tuple[int, int]:
    """Position de l'avatar : juste à gauche du titre, centré verticalement sur lui."""
    left, top, _, bottom = TITLE_BOX[joining]

    return left - AVATAR_GAP - AVATAR_SIZE, (top + bottom) // 2 - AVATAR_SIZE // 2


def _translate_title(draw: ImageDraw.ImageDraw, joining: bool, language: str) -> None:
    """Le titre français est imprimé sur la carte : dans une autre langue, on le remplace."""
    if language == "fr":
        return

    left, top, right, bottom = TITLE_BOX[joining]
    draw.rectangle((left - 4, top - 4, right + 4, bottom + 4), fill="white")
    title = t(language, "card.welcome" if joining else "card.goodbye")
    draw.text((left, bottom), title, font=get_font(68, bold=True), fill=INK, anchor="ls")


async def generate_welcome_card(member: discord.Member, joining: bool, message: str, language: str = "fr") -> Path:
    """Carte d'arrivée / de départ : la carte du robot + l'avatar, le pseudo et `message` dessous."""
    card = CARDS_PATH / ("bienvenue.png" if joining else "au_revoir.png")
    canvas = Image.open(card).convert("RGBA")
    draw = ImageDraw.Draw(canvas)
    _translate_title(draw, joining, language)

    try:
        avatar = await download_avatar(member)
    except Exception:
        avatar = None

    avatar_x, avatar_y = _layout(joining)
    paste_circle(canvas, avatar, avatar_x, avatar_y, AVATAR_SIZE, outline=6)

    # Pseudo centré sous la photo ; trop long pour ça, il s'aligne à gauche comme la phrase
    center = avatar_x + AVATAR_SIZE // 2
    name_y = avatar_y + AVATAR_SIZE + 30
    font, name = fit_text(draw, member.display_name, 56, 2 * (center - 20), bold=True)

    if name == printable(member.display_name, bold=True):
        draw_centered(draw, name, center, name_y, font)
    else:
        font, name = fit_text(draw, member.display_name, 56, MESSAGE_RIGHT - avatar_x, bold=True)
        draw.text((avatar_x, name_y), name, font=font, fill=INK, anchor="la")

    # Phrase sur une seule ligne, alignée sur le bord gauche de la photo, jusqu'au robot
    font, line = fit_text(draw, message, 34, MESSAGE_RIGHT - avatar_x, bold=False)
    draw.text((avatar_x, name_y + 90), line, font=font, fill=MUTED, anchor="la")

    return save_temp_png(canvas, member.id)
