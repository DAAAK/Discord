"""Mots du pendu : des mots courants, en français ou en anglais selon la langue du bot (onglet Général du site).
Sans accents ni espaces, pour qu'une lettre tapée (« E ») trouve toujours toutes ses places dans le mot."""
import json
import random
from pathlib import Path

HANGMAN_WORDS: dict[str, list[str]] = json.loads((Path(__file__).with_name("words.json")).read_text(encoding="utf-8"))


def random_word(language: str) -> str:
    return random.choice(HANGMAN_WORDS.get(language) or HANGMAN_WORDS["fr"])
