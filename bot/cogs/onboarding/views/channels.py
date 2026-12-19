import discord

from services.permissions import MODULES

from .confirm import ConfirmView
from .session import SessionView


def modules_with_channel(session) -> list[str]:
    return [key for key in session.modules if MODULES[key].channel]


def first_channel_view(session) -> SessionView:
    pending = modules_with_channel(session)

    return ChannelView(session, pending, 0) if pending else ConfirmView(session)


class ChannelView(SessionView):
    """Étape 2/3 : un salon par module, un module à la fois."""

    def __init__(self, session, pending: list[str], index: int):
        super().__init__(session)
        self.pending = pending
        self.index = index
        self.module = MODULES[pending[index]]

        current = session.guild.get_channel(session.channels.get(self.module.key, 0))

        select = discord.ui.ChannelSelect(
            placeholder=self.module.channel,
            channel_types=[discord.ChannelType.text, discord.ChannelType.news],
            default_values=[current] if current else [],
            min_values=0,
            max_values=1,
            row=0,
        )
        select.callback = self.on_select
        self.select = select
        self.add_item(select)

    def render(self) -> dict:
        return {
            "content": (
                f"**Étape 2/3 — Salons** ({self.index + 1}/{len(self.pending)})\n"
                f"{self.module.emoji} **{self.module.label}** : "
                f"choisis le {self.module.channel.lower()}."
            ),
            "embed": None,
        }

    async def on_select(self, interaction: discord.Interaction) -> None:
        if self.select.values:
            self.session.channels[self.module.key] = self.select.values[0].id
        else:
            self.session.channels.pop(self.module.key, None)

        await interaction.response.defer()

    def _step(self, offset: int) -> SessionView:
        from .modules import ModulesView

        index = self.index + offset

        if index < 0:
            return ModulesView(self.session)

        if index >= len(self.pending):
            return ConfirmView(self.session)

        return ChannelView(self.session, self.pending, index)

    @discord.ui.button(label="Retour", emoji="◀️", style=discord.ButtonStyle.secondary, row=1)
    async def back(self, interaction: discord.Interaction, _button) -> None:
        await self.go_to(interaction, self._step(-1))

    @discord.ui.button(label="Suivant", emoji="▶️", style=discord.ButtonStyle.primary, row=1)
    async def forward(self, interaction: discord.Interaction, _button) -> None:
        await self.go_to(interaction, self._step(1))
