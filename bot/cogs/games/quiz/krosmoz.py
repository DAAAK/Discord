"""Quiz perso « Krosmoz » : les persos des séries Wakfu et Dofus, et les dieux (krosmoz.json, liste faite à la main).
AniList ne liste pas ces séries françaises : chaque perso a son image dans krosmoz_images/ (fichier `file`).
Un perso sans image dans ce dossier n'est pas tiré."""
import json
import random
from collections import defaultdict, deque
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import discord
from PIL import Image, UnidentifiedImageError

from cogs.blindtest.answers import normalize
from cogs.gacha.anilist import Character

IMAGES = Path(__file__).with_name("krosmoz_images")
PAGES = {"en": "https://wakfu.fandom.com/wiki/", "fr": "https://wakfu.fandom.com/fr/wiki/"}
CHARACTERS = json.loads(Path(__file__).with_name("krosmoz.json").read_text(encoding="utf-8"))
REVEAL = "krosmoz.jpg"  # l'image nette jointe à la réponse
RECENT = 20  # persos récents évités, par serveur
_recent: dict[int, deque] = defaultdict(lambda: deque(maxlen=RECENT))


def available() -> list[dict]:
    """Les persos dont l'image est dans krosmoz_images/."""
    return [entry for entry in CHARACTERS if (IMAGES / entry["file"]).is_file()]


def answers(entry: dict) -> set[str]:
    return {normalize(answer) for answer in [*entry["answers"], entry["name"]]}


def _open(entry: dict) -> Image.Image | None:
    try:
        with Image.open(IMAGES / entry["file"]) as picture:
            return picture.convert("RGB")
    except (OSError, UnidentifiedImageError) as error:
        print(f"⚠️ Quiz Krosmoz : image illisible ({entry['file']}) : {error}")
        return None


async def pick_krosmoz(guild_id: int) -> tuple[Character, Image.Image, set[str]] | None:
    """Un perso du Krosmoz pas sorti récemment sur ce serveur, avec son image et les réponses acceptées."""
    entries = available()
    recent = _recent[guild_id]
    pool = [entry for entry in entries if entry["name"] not in recent] or entries
    for entry in random.sample(pool, len(pool)):
        if (picture := _open(entry)) is not None:
            recent.append(entry["name"])
            url = PAGES[entry["wiki"]] + quote(entry["page"].replace(" ", "_"))
            return Character(0, entry["name"], entry["series"], f"attachment://{REVEAL}", url), picture, answers(entry)
    return None


def reveal_files(character: Character, picture: Image.Image | None) -> list[discord.File]:
    """L'image nette à joindre à la réponse (persos du Krosmoz : pas d'adresse web), ou rien."""
    if picture is None or character.image != f"attachment://{REVEAL}":
        return []
    buffer = BytesIO()
    picture.save(buffer, "JPEG", quality=88)
    buffer.seek(0)
    return [discord.File(buffer, filename=REVEAL)]
