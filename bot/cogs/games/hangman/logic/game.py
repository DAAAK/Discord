import discord

from cogs.games.hangman.logic.embed import HangmanEmbedMixin


class HangmanGame(HangmanEmbedMixin):

    MAX_ERRORS = 7

    def __init__(
        self,
        word: str,
        started_by: discord.Member,
    ):
        self.word = word.upper()
        self.started_by = started_by

        self.guessed_letters: set[str] = set()
        self.wrong_letters: set[str] = set()

        self.errors = 0
        self.finished = False

        self.message: discord.Message | None = None

    # =====================================================
    # DISPLAY WORD
    # =====================================================

    def display_word(self) -> str:

        result = []

        for char in self.word:

            if not char.isalpha():
                result.append(char)

            elif char in self.guessed_letters:
                result.append(char)

            else:
                result.append("_")

        return " ".join(result)

    # =====================================================
    # WIN
    # =====================================================

    def is_won(self) -> bool:

        for char in self.word:

            if char.isalpha() and char not in self.guessed_letters:
                return False

        return True
