"""Noms et descriptions des slash commands en français et en anglais (shared/commands.json).

Chaque serveur reçoit ses commandes dans sa langue (core/guild_commands.py) ; le menu d'aide,
/admin et le site s'en servent aussi. La clé d'une commande est son nom dans le code.
"""
import json
import re

from services.i18n import LOCALES_PATH

PATH = LOCALES_PATH.parents[1] / "shared" / "commands.json"
LANGUAGES = ("fr", "en")
NAME = re.compile(r"^[-_\w]{1,32}$")


def load(path=PATH) -> dict:
    """Lit le fichier et refuse ce que Discord refuserait (le message dit quelle commande corriger)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = [(f"groupe {key}", value) for key, value in data["groups"].items()]
    for key, command in data["commands"].items():
        if command.get("group") and command["group"] not in data["groups"]:
            raise ValueError(f"commands.json : {key} est dans le groupe inconnu {command['group']}")
        entries.append((key, command))
        entries += [(f"{key} > option {name}", value) for name, value in command.get("options", {}).items()]
    for where, entry in entries:
        for language in LANGUAGES:
            name, description = entry[language]
            if not NAME.match(name) or name != name.lower():
                raise ValueError(f"commands.json : nom invalide pour {where} ({language}) : {name!r}")
            if not 1 <= len(description) <= 100:
                raise ValueError(f"commands.json : description de {where} ({language}) vide ou trop longue")
        if any(not 1 <= len(text) <= 100 for text in entry.get("choices", {}).values()):
            raise ValueError(f"commands.json : choix anglais de {where} vide ou trop long")
    return data


DATA = load()


def _language(language: str) -> str:
    return language if language in LANGUAGES else "fr"


def command_name(key: str, language: str) -> str:
    """« pieces ajouter » pour add-coins en français ; la clé telle quelle si elle n'est pas dans le fichier."""
    command = DATA["commands"].get(key)
    if command is None:
        return key
    language = _language(language)
    name = command[language][0]
    group = command.get("group")
    return f"{DATA['groups'][group][language][0]} {name}" if group else name


def command_description(key: str, language: str, fallback: str = "") -> str:
    command = DATA["commands"].get(key)
    return command[_language(language)][1] if command else fallback


def slash(key: str, language: str) -> str:
    """« /pieces ajouter » : pour citer une commande dans un message."""
    return f"/{command_name(key, language)}"
