"""Pendu : des mots courants dans la langue du bot, sans accents (une lettre tapée les trouve toutes)."""
from cogs.games.hangman.logic.words import HANGMAN_WORDS, random_word


def test_words_follow_the_bot_language():
    assert random_word("fr") in HANGMAN_WORDS["fr"] and random_word("en") in HANGMAN_WORDS["en"]
    assert random_word("de") in HANGMAN_WORDS["fr"]  # langue inconnue : français
    for words in HANGMAN_WORDS.values():
        assert len(words) > 100 and all(word.isascii() and word.isalpha() and word.isupper() for word in words)
    assert "NARUTO" not in HANGMAN_WORDS["fr"] + HANGMAN_WORDS["en"]  # plus de persos d'anime


def test_no_word_comes_back_before_all_the_others():
    words = HANGMAN_WORDS["en"]
    first = [random_word("en", 42) for _ in words]
    assert sorted(first) == sorted(words)  # chaque mot une fois
    assert random_word("en", 42) in words  # puis un nouveau paquet
