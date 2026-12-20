"""Une manche « suite des paroles » : l'extrait chante les lignes affichées puis se coupe ; chaque mot
de la ligne suivante rapporte 1 point au premier qui l'écrit. Les morceaux sans paroles synchronisées
sont passés."""
import asyncio

import discord

from cogs.music.lyrics.lrclib import find_lyrics
from utils.collector import MessageCollector

from .answers import BRACKETS
from .clips import STARTUP_CHECK, play_next
from .lyrics_puzzle import Puzzle, found_blanks, make_puzzle, render
from .song import Song

ANSWER_AFTER = 25  # secondes pour trouver la suite, une fois la musique coupée


async def prepare_lyrics(song: Song, info: dict) -> bool:
    """Paroles synchronisées du morceau (yt-dlp donne souvent l'artiste et le titre exacts) et
    choix des lignes ; False si rien d'utilisable : le morceau est passé."""
    artist = (info.get("artist") or "").split(",")[0].strip()
    title = f"{artist} - {info['track']}" if artist and info.get("track") else song.title
    # La chaîne ne sert que si le titre n'a pas l'artiste : les vidéos « paroles » viennent souvent de
    # chaînes de fans (« Paroles Musique »), dont le nom fausserait la recherche
    channel = None if " - " in title else info.get("uploader") or info.get("channel")
    lyrics = await find_lyrics(title, artist or channel, song.duration)
    puzzle = make_puzzle(lyrics.synced) if lyrics else None

    if puzzle is None:
        return False
    song.clip, song.puzzle = (puzzle.start, puzzle.seconds), puzzle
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
        deadline = asyncio.get_running_loop().time() + seconds

        async with MessageCollector(self.bot, self.channel.id) as messages:
            while puzzle.missing() and (message := await messages.next(deadline)) is not None:
                found = found_blanks(message.content, puzzle)
                if not found:
                    continue

                for blank in found:
                    blank.finder = message.author.id
                    self.scores[message.author.id] = self.scores.get(message.author.id, 0) + 1
                    await self._reward(message.author)

                await message.add_reaction("✅")
                words = ", ".join(f"**{blank.word}**" for blank in found)
                await self.channel.send(self._t("blindtest.word_found", user=message.author.mention, words=words,
                                                points=len(found), xp=self.xp_per_point * len(found)))
                try:
                    await board.edit(content=f"{header}\n\n{render(puzzle)}")
                except discord.HTTPException:
                    pass
