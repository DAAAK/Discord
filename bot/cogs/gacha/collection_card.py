"""Carte de collection d'un anime (/collection anime:…) : l'affiche de l'anime, le palier du membre et les portraits
de ses persos de cet anime (cadre de la couleur de leur rareté), en une image à partager."""
import asyncio
import unicodedata
from io import BytesIO

import discord
from PIL import Image, ImageDraw

from services.images.fonts import get_font

from .rarity import BY_KEY

COLUMNS, SHOWN = 6, 24
CARD, GAP, HEADER = (110, 150), 14, 190
COVER = (120, 170)
BACKGROUND, TEXT, MUTED = (24, 25, 38), (240, 240, 245), (150, 150, 165)


def _printable(text: str) -> str:
    """Sans emojis (la police ne les dessine pas : carrés vides)."""
    return "".join(c for c in text if unicodedata.category(c) not in ("So", "Cs", "Mn", "Cf")).strip() or "?"


def _fit(picture: Image.Image, size: tuple[int, int]) -> Image.Image:
    ratio = max(size[0] / picture.width, size[1] / picture.height)
    picture = picture.resize((round(picture.width * ratio), round(picture.height * ratio)), Image.Resampling.LANCZOS)
    left, top = (picture.width - size[0]) // 2, (picture.height - size[1]) // 2
    return picture.crop((left, top, left + size[0], top + size[1]))


def render(anime: str, subtitle: str, cover: Image.Image | None, cards: list[dict], pictures: list) -> BytesIO:
    rows = max(1, (min(len(cards), SHOWN) + COLUMNS - 1) // COLUMNS)
    width = GAP + COLUMNS * (CARD[0] + GAP)
    image = Image.new("RGB", (width, HEADER + rows * (CARD[1] + GAP) + GAP), BACKGROUND)
    draw = ImageDraw.Draw(image)
    if cover is not None:
        image.paste(_fit(cover, COVER), (GAP, GAP))
    x = GAP * 2 + COVER[0]
    draw.text((x, GAP + 30), _printable(anime)[:40], font=get_font(34, True), fill=TEXT)
    draw.text((x, GAP + 85), _printable(subtitle), font=get_font(22, True), fill=MUTED)
    for index, (card, picture) in enumerate(zip(cards[:SHOWN], pictures)):
        left = GAP + (index % COLUMNS) * (CARD[0] + GAP)
        top = HEADER + (index // COLUMNS) * (CARD[1] + GAP)
        color = BY_KEY[card["rarity"]].color if card["rarity"] in BY_KEY else 0x95A5A6
        draw.rectangle((left - 4, top - 4, left + CARD[0] + 3, top + CARD[1] + 3), fill=f"#{color:06x}")
        if picture is not None:
            image.paste(_fit(picture, CARD), (left, top))
        else:
            draw.rectangle((left, top, left + CARD[0], top + CARD[1]), fill=(36, 38, 56))
            draw.text((left + 6, top + 6), _printable(card["name"])[:14], font=get_font(14, True), fill=TEXT)
    buffer = BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    return buffer


async def collection_card(anime: str, subtitle: str, cover_url: str | None, cards: list[dict]) -> discord.File | None:
    """L'image, ou None si elle n'a pas pu être faite (le texte suffit alors)."""
    from cogs.games.quiz.picture import download_picture  # ici : ce module importe déjà cogs.gacha
    try:
        cover, *pictures = await asyncio.gather(download_picture(cover_url),
                                                *(download_picture(card.get("image")) for card in cards[:SHOWN]))
        buffer = await asyncio.to_thread(render, anime, subtitle, cover, cards, pictures)
    except Exception as error:
        print(f"⚠️ Gacha : carte de collection impossible : {error}")
        return None
    return discord.File(buffer, filename="collection.png")
