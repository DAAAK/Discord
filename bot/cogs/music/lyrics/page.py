"""Boutons de la page des paroles : décaler les paroles à l'oreille (le délai du vocal varie selon la
connexion de chacun). Le décalage choisi est retenu pour les prochaines pages du membre."""
import asyncio

import discord

STEP = 0.5  # secondes par clic
LIFETIME = 14 * 60  # comme la page : Discord n'autorise plus à la modifier après 15 minutes

_offsets: dict[tuple[int, int], float] = {}  # (serveur, membre) → décalage retenu


class LyricsPage(discord.ui.View):

    def __init__(self, guild_id: int, user_id: int):
        super().__init__(timeout=LIFETIME)
        self.key = (guild_id, user_id)
        self.offset = _offsets.get(self.key, 0.0)
        self.nudge = asyncio.Event()  # réveille la page tout de suite après un clic

    async def _shift(self, interaction: discord.Interaction, step: float) -> None:
        self.offset = round(self.offset + step, 1)
        _offsets[self.key] = self.offset
        await interaction.response.defer()
        self.nudge.set()

    @discord.ui.button(label="Paroles trop tôt", emoji="⏪", style=discord.ButtonStyle.secondary)
    async def delay(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._shift(interaction, -STEP)

    @discord.ui.button(label="Paroles trop tard", emoji="⏩", style=discord.ButtonStyle.secondary)
    async def hurry(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        await self._shift(interaction, STEP)

    async def pause(self, seconds: float) -> None:
        """Attend `seconds`, ou moins si le membre a décalé les paroles entre-temps."""
        self.nudge.clear()
        try:
            await asyncio.wait_for(self.nudge.wait(), seconds)
        except asyncio.TimeoutError:
            pass
