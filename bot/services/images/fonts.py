from functools import lru_cache

from PIL import ImageFont

from .paths import ASSETS_PATH

# Police embarquée dans le repo (DejaVu Sans, licence libre) : même rendu en local et sur le
# serveur, accents et caractères spéciaux compris, sans dépendre des polices installées.
FONTS_PATH = ASSETS_PATH / "fonts"
FONT_FILES = {False: "DejaVuSans.ttf", True: "DejaVuSans-Bold.ttf"}


@lru_cache(maxsize=64)
def get_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONTS_PATH / FONT_FILES[bold]

    if path.exists():
        return ImageFont.truetype(str(path), size)

    print(f"⚠️ Police introuvable : {path} (police de secours, sans accents)")
    return ImageFont.load_default(size=size)


@lru_cache(maxsize=16)
def get_western_font(size: int) -> ImageFont.FreeTypeFont:
    """Police « far west » (Rye, licence OFL) des affiches WANTED ; sinon la police normale."""
    path = FONTS_PATH / "Rye-Regular.ttf"

    return ImageFont.truetype(str(path), size) if path.exists() else get_font(size, bold=True)
