"""/history en pages (boutons ◀ ▶) : les morceaux lancés, du plus récent au plus ancien."""
import discord

from ..formatting import format_duration

PAGE_SIZE = 10


def page_count(entries: list[dict]) -> int:
    return max(1, -(-len(entries) // PAGE_SIZE))


def entry_line(number: int, entry: dict) -> str:
    title = entry["title"].replace("[", "(").replace("]", ")")  # les crochets casseraient le lien
    song = f"[{title}](<{entry['url']}>)" if entry["url"] else f"**{title}**"
    who = "🎧 DJ" if entry["isdj"] else (f"<@{entry['requesterid']}>" if entry["requesterid"] else "?")
    when = f"<t:{int(entry['playedat'].timestamp())}:R>"
    duration = f" `{format_duration(entry['duration'])}`" if entry["duration"] else ""
    return f"`{number}.` {song}{duration}\n   {who} • {when}"


def history_embed(entries: list[dict], page: int = 0) -> discord.Embed:
    embed = discord.Embed(title="🕘 Historique de la musique", color=discord.Color.blurple())
    if not entries:
        embed.description = "Aucune musique lancée pour l'instant. Utilise /jouer (ou /play) !"
        return embed

    start = page * PAGE_SIZE
    embed.description = "\n".join(
        entry_line(start + offset + 1, entry) for offset, entry in enumerate(entries[start:start + PAGE_SIZE])
    )
    embed.set_footer(text=f"{len(entries)} morceau(x) • page {page + 1}/{page_count(entries)}")
    return embed


class HistoryView(discord.ui.View):
    """Boutons de pages, pour celui qui a lancé la commande (3 minutes)."""

    def __init__(self, viewer_id: int, entries: list[dict]):
        super().__init__(timeout=180)
        self.viewer_id, self.entries, self.page = viewer_id, entries, 0
        self._refresh()

    def _refresh(self) -> None:
        self.previous.disabled = self.page == 0
        self.next.disabled = self.page >= page_count(self.entries) - 1

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.viewer_id

    async def _show(self, interaction: discord.Interaction, step: int) -> None:
        self.page += step
        self._refresh()
        await interaction.response.edit_message(embed=history_embed(self.entries, self.page), view=self)

    @discord.ui.button(emoji="◀️", style=discord.ButtonStyle.secondary)
    async def previous(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, -1)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._show(interaction, 1)
