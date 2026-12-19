"""Traductions des textes du bot (français / anglais), choisies par serveur sur le site."""
import json
from pathlib import Path

LOCALES_PATH = Path(__file__).resolve().parents[2] / "locales"
LANGUAGES = ("fr", "en")
DEFAULT_LANGUAGE = "fr"

_STRINGS: dict[str, dict[str, str]] = {
    language: json.loads((LOCALES_PATH / f"{language}.json").read_text(encoding="utf-8"))
    for language in LANGUAGES
}


def t(language: str | None, key: str, **values) -> str:
    """Texte `key` dans la langue demandée (sinon en français), avec ses {valeurs} remplies."""
    text = _STRINGS.get(language or DEFAULT_LANGUAGE, {}).get(key) or _STRINGS[DEFAULT_LANGUAGE].get(key, key)

    return text.format(**values) if values else text


def missing_keys() -> dict[str, set[str]]:
    """Clés présentes dans une langue mais pas dans l'autre (vérifié par les tests)."""
    keys = {language: set(strings) for language, strings in _STRINGS.items()}
    every = set.union(*keys.values())

    return {language: every - found for language, found in keys.items() if every - found}
