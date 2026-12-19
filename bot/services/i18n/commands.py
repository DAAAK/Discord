"""Descriptions des slash commands en anglais (shared/commands.en.json, clé = texte français).

Le fichier est dans shared/ : le site l'utilise aussi pour son onglet Commandes.
"""
import json

import discord
from discord import app_commands

from services.i18n import LOCALES_PATH

SHARED_PATH = LOCALES_PATH.parents[1] / "shared"

_ENGLISH: dict[str, str] = json.loads((SHARED_PATH / "commands.en.json").read_text(encoding="utf-8"))
ENGLISH_LOCALES = {discord.Locale.american_english, discord.Locale.british_english}
_Where = app_commands.TranslationContextLocation
TRANSLATED = {_Where.command_description, _Where.group_description, _Where.parameter_description, _Where.choice_name}


def describe(text: str, language: str) -> str:
    """Description d'une commande dans la langue du serveur (menu /help)."""
    return _ENGLISH.get(text, text) if language == "en" else text


def untranslated(texts: list[str]) -> list[str]:
    """Textes de commandes sans traduction anglaise (vérifié par les tests)."""
    return [text for text in texts if text not in _ENGLISH]


class CommandTranslator(app_commands.Translator):
    """Discord affiche ces descriptions aux membres dont l'application est en anglais."""

    async def translate(
        self, string: app_commands.locale_str, locale: discord.Locale, context: app_commands.TranslationContext
    ) -> str | None:
        # Les noms (/rank, user...) restent les mêmes partout : seuls les textes sont traduits.
        if locale not in ENGLISH_LOCALES or context.location not in TRANSLATED:
            return None

        return _ENGLISH.get(string.message)
