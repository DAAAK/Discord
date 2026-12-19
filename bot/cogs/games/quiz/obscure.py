"""Image du quiz perso cachée : pixelisée (gros carrés) ou floue, puis de plus en plus nette."""
import asyncio
from io import BytesIO

import discord
from PIL import Image, ImageFilter

from services.i18n import t

WIDTH = 320
STAGES = (6, 12, 24)  # carrés de large : de très flou à reconnaissable
STAGE_SECONDS = 12
BLUR = 110  # flou : rayon = BLUR / carrés de large (≈ 18, 9 puis 5 pixels)


def _file(image: Image.Image) -> discord.File:
    buffer = BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    return discord.File(buffer, filename="quiz.png")


def pixelated(picture: Image.Image, blocks: int) -> discord.File:
    """L'image réduite à `blocks` carrés de large, puis agrandie sans lissage (gros pixels)."""
    ratio = picture.height / picture.width
    small = picture.resize((blocks, max(1, round(blocks * ratio))), Image.Resampling.BILINEAR)
    return _file(small.resize((WIDTH, round(WIDTH * ratio)), Image.Resampling.NEAREST))


def blurred(picture: Image.Image, blocks: int) -> discord.File:
    """L'image floue, d'autant moins que `blocks` est grand (même échelle que pixelated)."""
    ratio = picture.height / picture.width
    big = picture.resize((WIDTH, round(WIDTH * ratio)), Image.Resampling.BILINEAR)
    return _file(big.filter(ImageFilter.GaussianBlur(BLUR / blocks)))


STYLES = {"pixel": pixelated, "flou": blurred}


def hidden(picture: Image.Image, stage: int, style: str = "pixel") -> discord.File:
    """L'image à l'étape `stage` (0 = la plus cachée)."""
    return STYLES[style](picture, STAGES[stage])


def stage_at(seconds: float) -> int:
    """L'étape d'image affichée après `seconds` secondes (0, 1 ou 2)."""
    return min(int(seconds // STAGE_SECONDS), len(STAGES) - 1)


async def sharpen_picture(message, picture: Image.Image, language: str, style: str = "pixel") -> None:
    """L'image du quiz devient plus nette toutes les STAGE_SECONDS (en parallèle de l'écoute du salon)."""
    for stage in range(1, len(STAGES)):
        await asyncio.sleep(STAGE_SECONDS)
        try:
            await message.edit(content=t(language, "quiz.clearer", stage=stage + 1, stages=len(STAGES)),
                               attachments=[hidden(picture, stage, style)])
        except discord.HTTPException:
            pass
