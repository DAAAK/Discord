"""Une manche : l'extrait joue, chaque chose à trouver (titre, et anime / film pour les
catalogues) rapporte 1 point au premier qui l'écrit (une ou deux choses par message), jusqu'à ce que tout soit trouvé ou le temps écoulé."""
import asyncio

import discord

from utils.collector import MessageCollector

from .clips import CLIP_SECONDS, play_next
from .guess import found_parts
from .recent import remember
from .song import Part, Song, song_parts

ANSWER_SECONDS = 25  # on peut encore répondre 10 s après la fin de l'extrait


class RoundMixin:

    async def _round(self, number: int) -> bool:
        """Une manche ; False si aucun morceau n'a pu être lu (la partie s'arrête)."""
        song = await play_next(self.voice, self.pool)

        if song is None:
            return False

        remember(self.channel.guild.id, song)  # la prochaine partie jouera d'abord les autres
        parts = song_parts(song)
        await self.channel.send(
            self._t("blindtest.round", number=number, total=self.rounds, seconds=CLIP_SECONDS) + "\n" + self._goal(parts)
        )

        try:
            missing = await self._collect(parts)
        finally:
            if self.voice.is_playing():
                self.voice.stop()

        if missing:
            await self.channel.send(self._t("blindtest.timeout", answer=self._answer(song)))
        return True

    def _goal(self, parts: list[Part]) -> str:
        if len(parts) == 1:
            if parts[0].label_key != "blindtest.part_title":  # générique : le cartoon seulement
                return self._t("blindtest.goal_one", work=self._t(parts[0].label_key))
            return self._t("blindtest.goal_title")
        return self._t("blindtest.goal_work", work=self._t(parts[0].label_key))

    def _answer(self, song: Song) -> str:
        return f"{song.title} — *{song.work}*" if song.work else song.title

    async def _collect(self, parts: list[Part]) -> list[Part]:
        """Attend les bonnes réponses ; retourne ce qui n'a pas été trouvé. Les messages envoyés
        pendant qu'on donne des points sont gardés (MessageCollector) : aucun n'est perdu."""
        remaining = list(parts)
        deadline = asyncio.get_running_loop().time() + ANSWER_SECONDS

        async with MessageCollector(self.bot, self.channel.id) as messages:
            while remaining and (message := await messages.next(deadline)) is not None:
                for part in found_parts(message.content, remaining):
                    remaining.remove(part)
                    await self._score(message, part)

        return remaining

    async def _score(self, message: discord.Message, part: Part) -> None:
        self.scores[message.author.id] = self.scores.get(message.author.id, 0) + 1
        await message.add_reaction("✅")
        await self.channel.send(self._t("blindtest.found", user=message.author.mention, part=self._t(part.label_key),
                                        answer=part.shown, xp=self.xp_per_point))
        await self._reward(message.author)
