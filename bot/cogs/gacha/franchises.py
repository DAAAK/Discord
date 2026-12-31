"""Animes en plusieurs saisons ou parties regroupés en un seul (shared/anime_franchises.json) : « JoJo's Bizarre
Adventure: Golden Wind » et « … Stone Ocean » comptent pour « JoJo's Bizarre Adventure » (collection, paliers, trio)."""
import json
import re
from pathlib import Path

PATH = Path(__file__).resolve().parents[3] / "shared" / "anime_franchises.json"
FRANCHISES: list[dict] = json.loads(PATH.read_text(encoding="utf-8"))["franchises"]


def simplify(title: str) -> str:
    """« JoJo’s Bizarre Adventure: STONE OCEAN » → « jojos bizarre adventure stone ocean »."""
    title = re.sub(r"['’`]", "", title.lower())
    return " ".join(re.sub(r"[^\w]+", " ", title).split())


def _starts(title: str, prefixes: list[str]) -> bool:
    return any(title == prefix or title.startswith(prefix + " ") for prefix in prefixes)


def franchise(title: str | None) -> str | None:
    """Le nom commun de l'anime s'il fait partie d'une série regroupée, sinon le titre tel quel."""
    if not title:
        return title
    simple = simplify(title)
    for entry in FRANCHISES:
        if _starts(simple, entry["match"]) and not _starts(simple, entry.get("except", [])):
            return entry["name"]
    return title


def is_grouped(anime: str | None) -> bool:
    return any(entry["name"] == anime for entry in FRANCHISES)


async def regroup_animes(bot) -> int:
    """Au démarrage : renomme tout de suite en base les animes regroupés (cartes possédées et copie du classement),
    sans attendre qu'AniList redonne chaque perso. Renvoie le nombre de cartes renommées."""
    renames = {anime: franchise(anime) for anime in await bot.database.stored_animes() if franchise(anime) != anime}
    return await bot.database.rename_animes(renames) if renames else 0
