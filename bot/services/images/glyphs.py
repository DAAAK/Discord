import unicodedata
from functools import lru_cache

from PIL import Image, ImageDraw

from .fonts import get_font

MISSING = "\U0010fffd"  # caractère qu'aucune police ne contient : dessine le « carré » de la police


@lru_cache(maxsize=8192)
def _render(char: str, bold: bool) -> bytes:
    image = Image.new("L", (48, 48))
    ImageDraw.Draw(image).text((8, 4), char, font=get_font(28, bold), fill=255)
    return image.tobytes()


def has_glyph(char: str, bold: bool = False) -> bool:
    """La police sait-elle dessiner ce caractère (sinon : un carré barré) ?"""
    if char.isspace() or unicodedata.category(char) == "Mn":  # espaces, accents combinés
        return True

    return _render(char, bold) != _render(MISSING, bold)


def printable(text: str, bold: bool = False) -> str:
    """Rend un texte dessinable : les lettres « stylées » (𝓓𝓪𝓴, Ｄａｋ...) redeviennent
    normales, les caractères introuvables dans la police (emoji...) sont retirés."""
    result = []

    for char in text:
        if has_glyph(char, bold):
            result.append(char)
        else:
            result.extend(c for c in unicodedata.normalize("NFKC", char) if has_glyph(c, bold))

    return " ".join("".join(result).split())
