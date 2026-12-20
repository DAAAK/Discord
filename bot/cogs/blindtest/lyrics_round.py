"""Une manche « suite des paroles » : l'extrait chante les lignes affichées puis se coupe ; le premier
qui écrit la ligne suivante exacte gagne 1 point par mot caché. Les morceaux sans paroles
synchronisées sont passés."""
import asyncio

import discord

from cogs.music.lyrics.lrclib import find_lyrics
from utils.collector import MessageCollector

from .answers import BRACKETS, is_exact
from .clips import STARTUP_CHECK, play_next
from .lyrics_puzzle import Puzzle, make_puzzle, render
from .song import Song

ANSWER_AFTER = 25  # secondes pour trouver la suite, une fois la musique coupée
SAME_AUDIO = 2  # secondes d'écart de durée tolérées : au-delà, pas le même enregistrement que LRCLIB


async def prepare_lyrics(song: Song, info: dict) -> bool:
    """Paroles synchronisées du morceau (yt-dlp donne souvent l'artiste et le titre exacts) et
    choix des lignes ; False si rien d'utilisable : le morceau est passé."""
    artist = (info.get("artist") or "").split(",")[0].strip()
    title = f"{artist} - {info['track']}" if artist and info.get("track") else song.title
    # La chaîne ne sert que si le titre n'a pas l'artiste : les vidéos « paroles » viennent souvent de
    # chaînes de fans (« Paroles Musique »), dont le nom fausserait la recherche
    channel = None if " - " in title else info.get("uploader") or info.get("channel")
    lyrics = await find_lyrics(title, artist or channel, song.duration)
    # Durées différentes (intro de clip, version radio…) : les horodatages ne collent pas à ce qu'on
    # entend, la musique se couperait au mauvais moment. Morceau passé.
    if lyrics is None or (lyrics.duration and song.duration and abs(lyrics.duration - song.duration) > SAME_AUDIO):
        return False
    puzzle = make_puzzle(lyrics.synced)

    if puzzle is None:
        return False
    song.clip, song.puzzle = (puzzle.start, puzzle.seconds), puzzle
    song.title = title  # YouTube Music : « Van Halen » → « Kaaris - Van Halen » (affiché à la fin)
    return True


class LyricsRoundMixin:

    async def _lyrics_round(self, number: int) -> bool:
        song = await play_next(self.voice, self.pool, prepare_lyrics)

        if song is None:
            return False

        puzzle: Puzzle = song.puzzle
        header = self._t("blindtest.lyrics_round", number=number, total=self.rounds, count=len(puzzle.blanks))
        board = await self.channel.send(f"{header}\n\n{render(puzzle)}")

        until_cut = max(0.0, puzzle.seconds - STARTUP_CHECK)  # l'extrait joue déjà depuis STARTUP_CHECK s
        cut = asyncio.create_task(self._announce_cut(until_cut))
        try:
            await self._fill_blanks(puzzle, board, header, until_cut + ANSWER_AFTER)
        finally:
            cut.cancel()
            if self.voice.is_playing():
                self.voice.stop()

        title = " ".join(BRACKETS.sub(" ", song.title).split()) or song.title  # sans « (Paroles/Lyrics) »
        await self.channel.send(self._t("blindtest.lyrics_reveal", title=title) + f"\n{render(puzzle, reveal=True)}")
        return True

    async def _announce_cut(self, delay: float) -> None:
        await asyncio.sleep(delay)
        await self.channel.send(self._t("blindtest.lyrics_cut", seconds=ANSWER_AFTER))

    async def _fill_blanks(self, puzzle: Puzzle, board: discord.Message, header: str, seconds: float) -> None:
        """Attend la ligne exacte ; une réponse fausse ne coûte rien, on peut réessayer jusqu'à la fin."""
        deadline = asyncio.get_running_loop().time() + seconds

        async with MessageCollector(self.bot, self.channel.id) as messages:
            while (message := await messages.next(deadline)) is not None:
                if not is_exact(message.content, puzzle):
                    continue

                puzzle.finder = message.author.id
                self.scores[message.author.id] = self.scores.get(message.author.id, 0) + puzzle.points
                for _ in range(puzzle.points):  # XP par point, comme les autres manches (plafonnée par jour)
                    await self._reward(message.author)

                await message.add_reaction("✅")
                await self.channel.send(self._t("blindtest.line_found", user=message.author.mention,
                                                points=puzzle.points, xp=self.xp_per_point * puzzle.points))
                try:
                    await board.edit(content=f"{header}\n\n{render(puzzle)}")
                except discord.HTTPException:
                    pass
                return
