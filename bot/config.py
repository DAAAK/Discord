import os
import shutil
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

# Mini-API interne lue par le site (statut, aperçus des cartes, recherche de musiques).
# Sans BOT_API_TOKEN, elle ne démarre pas. Sur Railway, le site la joint par le réseau privé.
BOT_API_TOKEN = os.getenv("BOT_API_TOKEN", "").strip()
BOT_API_PORT = get_optional_int("BOT_API_PORT") or 8080
# Adresse du site (ex. https://krote.up.railway.app) : bouton « Voir ma page » sous /profile
SITE_URL = os.getenv("SITE_URL", "").strip().rstrip("/")

# Sauvegarde nocturne de la base : envoyée dans ce salon, sinon en message privé au propriétaire.
BACKUP_CHANNEL_ID = get_optional_int("BACKUP_CHANNEL_ID")

def find_ffmpeg() -> str:
    """FFMPEG_PATH s'il existe sur cette machine, sinon le ffmpeg installé (ex. dans l'image Docker).

    Évite qu'un chemin Windows copié depuis le .env local (E:\\ffmpeg\\...) casse la musique sur le serveur.
    """
    wanted = os.getenv("FFMPEG_PATH", "").strip()

    if wanted and (Path(wanted).is_file() or shutil.which(wanted)):
        return wanted

    found = shutil.which("ffmpeg")

    if wanted:
        print(f"⚠️ FFMPEG_PATH introuvable sur cette machine ({wanted}) : utilisation de {found or 'ffmpeg'}.")
    elif found is None:
        print("⚠️ ffmpeg introuvable : la musique ne pourra pas être jouée (installe ffmpeg ou renseigne FFMPEG_PATH).")

    return found or "ffmpeg"


FFMPEG_PATH = find_ffmpeg()
