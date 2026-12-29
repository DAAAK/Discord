import asyncio

import discord
from discord.ext import commands

from services.economy import coins, reward_game
from services.game_gain import game_gain_text
from services.i18n import t
from services.xp.games import reward_game_xp

from .lyrics_round import LyricsRoundMixin
from .round import RoundMixin
from .song import Song

PAUSE_SECONDS = 4
MEDALS = ["🥇", "🥈", "🥉"]


class BlindtestGame(LyricsRoundMixin, RoundMixin):
    """Une partie : un extrait par manche ; chaque bonne réponse rapporte 1 point et de l'XP."""

    def __init__(self, bot: commands.Bot, channel, voice: discord.VoiceClient, songs: list[Song], rounds: int,
                 language: str, replay: discord.ui.View | None = None, xp_per_point: int = 25, lyrics: bool = False):
        self.lyrics = lyrics  # mode « paroles à trous » (lyrics_round.py) au lieu de « trouve le titre »
        self.bot, self.channel, self.voice, self.replay = bot, channel, voice, replay
        self.xp_per_point = xp_per_point  # réglage blindtestXp (onglet XP du site), affiché à chaque point
        # Les morceaux en trop servent de remplaçants quand un extrait est illisible
        self.pool, self.rounds, self.language = iter(songs), min(rounds, len(songs)), language
        self.scores: dict[int, float] = {}  # 0,5 point pour l'artiste ou le titre d'un « Artiste - Morceau »
        self.balances: dict[int, int] = {}  # solde de chaque joueur après les pièces de fin de partie

    def _t(self, key: str, **values) -> str:
        return t(self.language, key, **values)

    async def run(self) -> None:
        try:
            for number in range(1, self.rounds + 1):
                if not await (self._lyrics_round(number) if self.lyrics else self._round(number)):
                    await self.channel.send(self._t("blindtest.lyrics_unplayable" if self.lyrics else "blindtest.unplayable"))
                    break
                await asyncio.sleep(PAUSE_SECONDS)
        finally:  # fin normale ou /blindtest-stop : pièces, scores et départ du vocal
            gains, options = await self._pay_points()  # avant tout le reste : une erreur ne doit pas l'empêcher
            try:
                if self.voice.is_connected():
                    await self.voice.disconnect(force=True)
            except Exception as error:
                print(f"⚠️ Blind test : départ du vocal impossible : {error}")
            embed = self.scoreboard(gains, options)
            message = await self.channel.send(embed=embed, view=self.replay)
            if self.replay is not None:
                self.replay.message = message

    def _points(self, points: float) -> str:
        """1 → « 1 », 0.5 → « 0,5 » (« 0.5 » en anglais)"""
        text = f"{points:g}"
        return text.replace(".", ",") if self.language == "fr" else text

    async def _reward(self, member: discord.Member, points: float = 1) -> None:
        await reward_game_xp(self.bot, member, "blindtestXp", self.channel, points)  # plafonnée par jour

    async def _pay_points(self) -> tuple[dict[int, int], dict | None]:
        """Pièces de fin de partie : un montant par point marqué (si l'économie est activée).
        Retourne les pièces vraiment gagnées par joueur (0 : plafond du jour atteint) et les réglages."""
        gains, options = {}, None
        for user_id, points in self.scores.items():
            member = self.channel.guild.get_member(user_id)
            try:
                if member is not None:
                    gains[user_id], options = await reward_game(self.bot, member, "blindtestPoint", points)
                    self.balances[user_id] = await self.bot.database.get_balance(member.guild.id, user_id)
            except Exception as error:
                print(f"⚠️ Blind test : pièces non versées à {user_id} : {error}")
        return gains, options

    def _gain(self, user_id: int, gains: dict[int, int], options: dict | None) -> str:
        text = game_gain_text(self.language, gains[user_id], options, "blindtestPoint",
                              self.balances.get(user_id)) if user_id in gains else ""
        return f" • {text}" if text else ""

    def scoreboard(self, gains: dict[int, int] | None = None, options: dict | None = None) -> discord.Embed:
        gains = gains or {}
        ranking = sorted(self.scores.items(), key=lambda item: item[1], reverse=True)
        lines = [
            self._t("blindtest.score_line", medal=MEDALS[i] if i < 3 else f"`#{i + 1}`", user=f"<@{user_id}>",
                    points=self._points(points))
            + self._gain(user_id, gains, options)
            for i, (user_id, points) in enumerate(ranking)
        ]
        embed = discord.Embed(title=self._t("blindtest.end_title"), color=discord.Color.gold())
        embed.description = "\n".join(lines) or self._t("blindtest.no_winner")
        if options and options["blindtestPoint"] > 0:
            embed.set_footer(text=self._t("economy.blindtest_footer", amount=coins(options["blindtestPoint"], options)))
        return embed
