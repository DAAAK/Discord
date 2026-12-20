"""Boutons de la page des paroles. 🎙️ Synchro : cliqué quand le membre entend une ligne commencer,
il mesure son délai réel (réseau + tampon audio de Discord, propre à chacun). ⏪ / ⏩ : retouches de
0,5 s. Le décalage obtenu est retenu pour les prochaines pages du membre."""
import asyncio
import bisect
from typing import Callable

import discord

STEP = 0.5  # secondes par clic sur ⏪ / ⏩
LIFETIME = 14 * 60  # comme la page : Discord n'autorise plus à la modifier après 15 minutes
# Le son compté est celui ENVOYÉ : on l'entend ~0,8 s plus tard, moins ~0,3 s d'affichage de la page
AUDIO_DELAY = 0.5
REACTION = 0.35  # entendre la ligne puis cliquer (réflexe + trajet du clic jusqu'au bot)
MAX_SYNC_JUMP = 6.0  # au-delà, le clic ne tombait sur aucune ligne : on ne touche à rien

_offsets: dict[tuple[int, int], float] = {}  # (serveur, membre) → décalage retenu


def nearest_line(starts: list[float], moment: float) -> float:
    index = bisect.bisect_left(starts, moment)
    return min(starts[max(0, index - 1):index + 1], key=lambda start: abs(start - moment))


class LyricsPage(discord.ui.View):

    def __init__(self, guild_id: int, user_id: int):
        super().__init__(timeout=LIFETIME)
        self.key = (guild_id, user_id)
        self.offset = _offsets.get(self.key, 0.0)
        self.nudge = asyncio.Event()  # réveille la page tout de suite après un clic
        # Mis à jour par la page en direct (live.py) : morceau en cours
        self.starts: list[float] = []  # début de chaque ligne (paroles synchronisées)
        self.sent_position: Callable[[], float | None] = lambda: None

    def heard(self, sent: float) -> float:
        """Où en est le morceau dans les oreilles du membre."""
        return max(0.0, sent - AUDIO_DELAY + self.offset)

    def _save(self, offset: float) -> None:
        self.offset = round(offset, 1)
        _offsets[self.key] = self.offset
        self.nudge.set()

    @discord.ui.button(label="Synchro", emoji="🎙️", style=discord.ButtonStyle.primary)
    async def sync(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        sent = self.sent_position()
        if sent is None or not self.starts:
            await interaction.response.send_message("🎙️ Pas de paroles synchronisées à caler en ce moment.",
                                                    ephemeral=True)
            return

        sent -= REACTION  # le moment où le membre a entendu la ligne
        line = nearest_line(self.starts, self.heard(sent))
        offset = line - (sent - AUDIO_DELAY)
        if abs(offset - self.offset) > MAX_SYNC_JUMP:
            await interaction.response.send_message("🎙️ Clique pile quand une ligne commence à être chantée.",
                                                    ephemeral=True)
            return
        await interaction.response.defer()
        self._save(offset)

    @discord.ui.button(label="Paroles trop tôt", emoji="⏪", style=discord.ButtonStyle.secondary)
    async def delay(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await interaction.response.defer()
        self._save(self.offset - STEP)

    @discord.ui.button(label="Paroles trop tard", emoji="⏩", style=discord.ButtonStyle.secondary)
    async def hurry(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await interaction.response.defer()
        self._save(self.offset + STEP)

    async def pause(self, seconds: float) -> None:
        """Attend `seconds`, ou moins si le membre a décalé les paroles entre-temps."""
        self.nudge.clear()
        try:
            await asyncio.wait_for(self.nudge.wait(), seconds)
        except asyncio.TimeoutError:
            pass
