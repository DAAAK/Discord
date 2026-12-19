from discord.ext import commands

from cogs.games.simple.coinflip import CoinflipCommands
from cogs.games.simple.dice import DiceCommands
from cogs.games.errors import GamesErrorHandler
from cogs.games.hangman.commands.hangman import HangmanCommands
from cogs.games.hangman.commands.letter import HangmanLetterProcessing
from cogs.games.hangman.commands.listener import HangmanListener
from cogs.games.hangman.commands.word import HangmanWordProcessing
from cogs.games.hangman.logic.game import HangmanGame
from cogs.games.hangman.logic.words import HANGMAN_WORDS
from cogs.games.quiz.command import QuizCommand
from cogs.games.rps.commands.rps import RPSCommands
from cogs.games.rps.commands.vs_bot import RPSVsBot
from cogs.games.rps.commands.vs_user import RPSVsUser


class GamesCog(
    GamesErrorHandler,
    HangmanWordProcessing,
    HangmanLetterProcessing,
    HangmanListener,
    HangmanCommands,
    RPSVsUser,
    RPSVsBot,
    RPSCommands,
    CoinflipCommands,
    DiceCommands,
    QuizCommand,
    commands.Cog,
):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

        self.active_hangman_games: dict[int, HangmanGame] = {}
        self.quiz_channels: set[int] = set()  # un seul quiz perso à la fois par salon

    HANGMAN_WORDS = HANGMAN_WORDS
