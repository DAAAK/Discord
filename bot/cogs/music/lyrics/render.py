"""Page des paroles : les lignes passées en petit, la ligne chantée en gros, les suivantes, puis
la barre de progression du morceau."""
import bisect

import discord

from ..formatting import format_duration
from ..models import MusicTrack
from .lrclib import Lyrics

BEFORE, AFTER = 2, 4  # lignes affichées autour de celle chantée
BAR = 14
PLAIN_LIMIT = 3800  # limite Discord d'une description : 4096


def current_index(lines: list[tuple[float, str]], position: float) -> int:
    """Indice de la ligne chantée (-1 avant la première)."""
    return bisect.bisect_right([start for start, _ in lines], position) - 1


def seconds_to_next_line(lines: list[tuple[float, str]], position: float) -> float | None:
    index = current_index(lines, position) + 1
    return lines[index][0] - position if index < len(lines) else None


def progress_bar(position: float, duration: int | None) -> str:
    if not duration:
        return f"`{format_duration(int(position))}`"
    filled = min(BAR, int(BAR * position / duration))
    return f"`{format_duration(int(position))}` {'▬' * filled}🔘{'▬' * (BAR - filled)} `{format_duration(duration)}`"


def synced_text(lines: list[tuple[float, str]], position: float) -> str:
    index = current_index(lines, position)
    shown = []
    for number in range(index - BEFORE, index + AFTER + 1):
        if not 0 <= number < len(lines):
            continue
        text = lines[number][1] or "♪"
        if number < index:
            shown.append(f"-# {text}")
        elif number == index:
            shown.append(f"### {text}")
        else:
            shown.append(text)
    if index < 0:
        shown.insert(0, "### ♪ ♪ ♪")  # intro, avant la première ligne
    return "\n".join(shown)


def lyrics_embed(track: MusicTrack, lyrics: Lyrics | None, position: float) -> discord.Embed:
    embed = discord.Embed(title=f"🎤 {track.title}"[:256], url=track.webpage_url, color=discord.Color.blurple())
    if track.thumbnail:
        embed.set_thumbnail(url=track.thumbnail)

    if lyrics is None:
        embed.description = "😶 Pas de paroles trouvées pour ce morceau."
    elif lyrics.synced:
        embed.description = synced_text(lyrics.synced, position)
    else:
        text = lyrics.plain if len(lyrics.plain) <= PLAIN_LIMIT else lyrics.plain[:PLAIN_LIMIT] + "\n…"
        embed.description = f"-# Paroles non synchronisées pour ce morceau\n\n{text}"

    embed.add_field(name="\u200b", value=progress_bar(position, track.duration), inline=False)
    return embed
