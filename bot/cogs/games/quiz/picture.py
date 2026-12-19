"""Image du quiz perso : la photo AniList (cachée puis de plus en plus nette : obscure.py)."""
import asyncio
import random
from io import BytesIO

import aiohttp
from PIL import Image, UnidentifiedImageError

from cogs.blindtest.answers import normalize

from cogs.gacha.anilist import AniListUnavailable, character_at

TIMEOUT = aiohttp.ClientTimeout(total=10)
MAX_BYTES = 5_000_000
PICK_TRIES = 3
# Mots trop courants pour valoir une réponse à eux seuls (« de », « no »…)
PARTICLES = {"de", "no", "la", "le", "di", "da", "du", "von", "van", "el"}


async def download_picture(url: str | None) -> Image.Image | None:
    if not url:
        return None
    try:
        async with aiohttp.ClientSession(timeout=TIMEOUT) as session:
            async with session.get(url) as response:
                if response.status != 200 or (response.content_length or 0) > MAX_BYTES:
                    return None
                data = await _read_all(response)
        return Image.open(BytesIO(data)).convert("RGB")
    except (aiohttp.ClientError, asyncio.TimeoutError, UnidentifiedImageError, OSError) as error:
        print(f"⚠️ Quiz : image illisible ({url}) : {error}")
        return None


async def _read_all(response: aiohttp.ClientResponse) -> bytes:
    """Toute l'image (content.read(n) ne rend que ce qui est déjà arrivé : image tronquée)."""
    data = bytearray()
    async for chunk in response.content.iter_chunked(65536):
        data += chunk
        if len(data) > MAX_BYTES:
            raise OSError("image trop lourde")
    return bytes(data)


def name_answers(name: str) -> set[str]:
    """Réponses acceptées : le nom complet (dans les deux sens), ou un des mots du nom.
    « Monkey D. Luffy » : « luffy », « monkey d luffy », « luffy monkey d »…"""
    words = normalize(name).split()
    answers = {" ".join(words), " ".join(reversed(words)), " ".join(word for word in words if len(word) > 1)}
    answers |= {word for word in words if len(word) >= 2 and word not in PARTICLES}

    return {answer for answer in answers if len(answer) >= 2}


def full_name_answers(name: str) -> set[str]:
    """Réponses acceptées : le nom complet, dans les deux sens (« yui hirasawa » ou « hirasawa yui »),
    avec ou sans les lettres seules (« monkey d luffy » ou « monkey luffy »). Le prénom seul ne suffit pas."""
    words = normalize(name).split()
    long_words = [word for word in words if len(word) > 1]
    answers = {" ".join(words), " ".join(reversed(words)), " ".join(long_words), " ".join(reversed(long_words))}
    return {answer for answer in answers if len(answer) >= 2}


async def pick_character(top: int):
    """Un perso au hasard parmi les `top` plus populaires, avec une image et un nom devinable."""
    for _ in range(PICK_TRIES):
        try:
            character = await character_at(random.randint(1, top))
        except AniListUnavailable:
            continue
        picture = await download_picture(character.image)
        if picture is not None and name_answers(character.name):
            return character, picture
    return None
