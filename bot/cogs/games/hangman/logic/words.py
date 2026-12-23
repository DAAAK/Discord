"""Mots du pendu : des mots courants, en français ou en anglais selon la langue du bot (onglet Général du site).
Sans accents ni espaces, pour qu'une lettre tapée (« E ») trouve toutes ses places dans le mot.

Chaque serveur pioche dans un paquet mélangé : un mot ne revient qu'une fois tous les autres sortis (environ
200 parties). Le paquet est en mémoire : un redémarrage du bot en mélange un nouveau."""
import json
import random
from pathlib import Path

HANGMAN_WORDS: dict[str, list[str]] = json.loads((Path(__file__).with_name("words.json")).read_text(encoding="utf-8"))
_decks: dict[tuple[int, str], list[str]] = {}  # (serveur, langue) → mots pas encore sortis


def random_word(language: str, guild_id: int = 0) -> str:
    words = HANGMAN_WORDS.get(language) or HANGMAN_WORDS["fr"]
    deck = _decks.get((guild_id, language))
    if not deck:
        deck = _decks[(guild_id, language)] = random.sample(words, len(words))
    return deck.pop()
