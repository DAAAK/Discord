import os
from pathlib import Path

from dotenv import load_dotenv

# bot/.env, quel que soit le dossier d'où le bot est lancé
load_dotenv(Path(__file__).resolve().with_name(".env"))


def get_required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"La variable d'environnement '{name}' est manquante.")

    return value


def get_optional_int(name: str) -> int | None:
    value = os.getenv(name)

    if not value:
        return None

    try:
        return int(value)
    except ValueError:
        raise RuntimeError(f"La variable '{name}' doit contenir un nombre entier.")


DISCORD_TOKEN = get_required_env("DISCORD_TOKEN")
DATABASE_URL = get_required_env("DATABASE_URL")

# Optionnel : le serveur d'origine du bot. Sert uniquement à rattacher les données
# créées avant le multi-serveur (XP, GIFs, webtoons...) à ce serveur, au premier démarrage.
# Les salons et modules de chaque serveur se choisissent avec /setup.
GUILD_ID = get_optional_int("GUILD_ID")

TWITCH_CLIENT_ID = get_required_env("TWITCH_CLIENT_ID")
TWITCH_CLIENT_SECRET = get_required_env("TWITCH_CLIENT_SECRET")

FFMPEG_PATH = get_required_env("FFMPEG_PATH")
