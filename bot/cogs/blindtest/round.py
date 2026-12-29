"""Une manche : l'extrait joue, chaque chose à trouver (titre, et anime / film pour les
catalogues) rapporte 1 point au premier qui l'écrit (une ou deux choses par message), jusqu'à ce que tout soit trouvé ou le temps écoulé."""
import asyncio
from datetime import timedelta

import discord

from utils.collector import MessageCollector

from .clips import CLIP_SECONDS, play_next
from .guess import found_parts
from .recent import remember
from .song import Part, Song, song_parts

ANSWER_SECONDS = 25  # on peut encore répondre 10 s après la fin de l'extrait
LATE_SECONDS = 2  # attente des messages envoyés à temps mais arrivés après la fin (délai de Discord)


class RoundMixin:

    async def _round(self, number: int) -> bool:
        """Une manche ; False si aucun morceau n'a pu être lu (la partie s'arrête). Les messages sont écoutés
        dès le lancement de l'extrait : une réponse rapide, avant l'annonce de la manche, compte aussi."""
        async with MessageCollector(self.bot, self.channel.id) as messages:
            song = await play_next(self.voice, self.pool)

            if song is None:
                return False

            remember(self.channel.guild.id, song)  # la prochaine partie jouera d'abord les autres
            parts = song_parts(song)
            await self.channel.send(self._t("blindtest.round", number=number, total=self.rounds, seconds=CLIP_SECONDS)
                                    + "\n" + self._goal(parts))

            try:
                missing = await self._collect(parts, messages)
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
        if parts[0].label_key == "blindtest.part_artist":  # « Artiste - Morceau » : 0,5 point chacun
            return self._t("blindtest.goal_artist", points=self._points(parts[0].points))
        return self._t("blindtest.goal_work", work=self._t(parts[0].label_key), points=self._points(parts[0].points))

    def _answer(self, song: Song) -> str:
        return f"{song.title} — *{song.work}*" if song.work else song.title

    async def _collect(self, parts: list[Part], messages: MessageCollector) -> list[Part]:
        """Attend les bonnes réponses ; retourne ce qui n'a pas été trouvé. Les messages envoyés
        pendant qu'on donne des points sont gardés (MessageCollector) : aucun n'est perdu. Un message envoyé
        juste avant la fin mais arrivé juste après (délai de Discord) compte : c'est son heure d'envoi qui fait foi."""
        remaining = list(parts)
        deadline = asyncio.get_running_loop().time() + ANSWER_SECONDS
        last_sent = discord.utils.utcnow() + timedelta(seconds=ANSWER_SECONDS)

        while remaining and (message := await messages.next(deadline + LATE_SECONDS)) is not None:
            if message.created_at > last_sent:
                continue  # envoyé après la fin : trop tard
            for part in found_parts(message.content, remaining):
                remaining.remove(part)
                await self._score(message, part)

        return remaining

    async def _score(self, message: discord.Message, part: Part) -> None:
        self.scores[message.author.id] = self.scores.get(message.author.id, 0) + part.points
        await message.add_reaction("✅")
        await self.channel.send(self._t("blindtest.found", user=message.author.mention, part=self._t(part.label_key),
                                        answer=part.shown, points=self._points(part.points),
                                        xp=round(self.xp_per_point * part.points)))
        await self._reward(message.author, part.points)
