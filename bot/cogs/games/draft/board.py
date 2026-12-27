"""Image du résultat du /draft : pour chaque stat, le perso de chaque joueur (image AniList, cadre de la couleur
de sa rareté) face à face avec sa valeur ; le gagnant de la stat en vert, égalité en jaune."""
import asyncio
import unicodedata
from io import BytesIO

import discord
from PIL import Image, ImageDraw

from services.images.fonts import get_font

from .pool import LABELS, RARITIES, STATS, Fighter
from .portraits import PORTRAIT, portrait

WIDTH, ROW, TOP = 900, 170, 70
BACKGROUND, PANEL, TEXT, MUTED = (24, 25, 38), (36, 38, 56), (240, 240, 245), (150, 150, 165)
WIN, LOSE, TIE = (87, 242, 135), (120, 120, 135), (250, 200, 80)
SIDES = ((52, 152, 219), (231, 76, 60))  # bleu / rouge comme les équipes de l'embed
def _short(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> str:
    """Coupe un nom trop long avec « … »."""
    if draw.textlength(text, font=font) <= width:
        return text
    while len(text) > 1 and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def _printable(text: str) -> str:
    """Sans emojis (la police ne les dessine pas : carrés vides)."""
    return "".join(c for c in text if unicodedata.category(c) not in ("So", "Cs", "Mn", "Cf")).strip() or "?"


def render(teams: tuple[dict[str, Fighter], dict[str, Fighter]], names: tuple[str, str], language: str,
           pictures: dict[int, Image.Image | None]) -> BytesIO:
    image = Image.new("RGB", (WIDTH, TOP + ROW * len(STATS) + 10), BACKGROUND)
    draw = ImageDraw.Draw(image)
    title, name_font, value_font, stat_font = get_font(30, True), get_font(20, True), get_font(54, True), get_font(22, True)
    for side, name in enumerate(names):
        x = 20 if side == 0 else WIDTH - 20
        draw.text((x, 20), _short(draw, _printable(name), title, 380), font=title, fill=SIDES[side], anchor="la" if side == 0 else "ra")
    for row, key in enumerate(STATS):
        y = TOP + row * ROW
        draw.rounded_rectangle((10, y, WIDTH - 10, y + ROW - 10), radius=14, fill=PANEL)
        values = [teams[side][key].stat(key) for side in (0, 1)]
        for side in (0, 1):
            fighter = teams[side][key]
            x = 20 if side == 0 else WIDTH - 20 - PORTRAIT[0]
            frame = RARITIES.get(fighter.rarity, {}).get("color", "#95A5A6")  # cadre : couleur de la rareté
            draw.rectangle((x - 4, y + 1, x + PORTRAIT[0] + 3, y + PORTRAIT[1] + 8), fill=frame)
            picture = pictures.get(fighter.id)
            if picture is not None:
                image.paste(picture, (x, y + 5))
            else:
                draw.rectangle((x, y + 5, x + PORTRAIT[0], y + 5 + PORTRAIT[1]), fill=BACKGROUND)
            mine, theirs = values[side], values[1 - side]
            color = WIN if mine > theirs else TIE if mine == theirs else LOSE
            text_x, anchor = (150, "l") if side == 0 else (WIDTH - 150, "r")
            draw.text((text_x, y + 50), str(mine), font=value_font, fill=color, anchor=anchor + "m")
            draw.text((text_x, y + 110), _short(draw, fighter.name, name_font, 220), font=name_font, fill=TEXT,
                      anchor=anchor + "m")
        label = LABELS[key].get(language) or LABELS[key]["fr"]
        draw.text((WIDTH // 2, y + 60), label.upper(), font=stat_font, fill=MUTED, anchor="mm")
        draw.text((WIDTH // 2, y + 100), "VS", font=name_font, fill=MUTED, anchor="mm")
    buffer = BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    return buffer


async def board_file(teams, names, language: str) -> discord.File | None:
    """L'image du résultat (None si elle n'a pas pu être faite : le résultat reste en texte)."""
    fighters = [fighter for team in teams for fighter in team.values()]
    try:
        found = await asyncio.gather(*(portrait(f) for f in fighters))
        buffer = await asyncio.to_thread(render, teams, names, language, {f.id: p for f, p in zip(fighters, found)})
    except Exception as error:  # une image ratée ne doit jamais bloquer la fin de partie (ni les pièces)
        print(f"⚠️ Draft : image du résultat impossible : {error}")
        return None
    return discord.File(buffer, filename="draft.png")
