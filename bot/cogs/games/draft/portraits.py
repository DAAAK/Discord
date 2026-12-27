"""Images AniList des persos du /draft, recadrées en portrait et gardées en mémoire (les mêmes persos reviennent)."""
from PIL import Image

from cogs.games.quiz.picture import download_picture

from .pool import Fighter

PORTRAIT = (110, 150)
_cache: dict[str, Image.Image] = {}
CACHE_SIZE = 300


async def portrait(fighter: Fighter) -> Image.Image | None:
    if not fighter.image:
        return None
    if fighter.image not in _cache:
        picture = await download_picture(fighter.image)
        if picture is None:
            return None
        if len(_cache) >= CACHE_SIZE:
            _cache.pop(next(iter(_cache)))
        _cache[fighter.image] = _fit(picture)
    return _cache[fighter.image]


def _fit(picture: Image.Image) -> Image.Image:
    """Recadre au centre au format portrait."""
    ratio = max(PORTRAIT[0] / picture.width, PORTRAIT[1] / picture.height)
    picture = picture.resize((round(picture.width * ratio), round(picture.height * ratio)), Image.Resampling.LANCZOS)
    left, top = (picture.width - PORTRAIT[0]) // 2, (picture.height - PORTRAIT[1]) // 2
    return picture.crop((left, top, left + PORTRAIT[0], top + PORTRAIT[1]))
