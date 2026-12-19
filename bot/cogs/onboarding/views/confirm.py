import discord

from utils.audit import audit

from ..embeds import summary_embed
from .session import SessionView


class ConfirmView(SessionView):
    """Étape 3/3 : récapitulatif + vérification des permissions des modules choisis."""

    def render(self) -> dict:
        session = self.session

        return {
            "content": None,
            "embed": summary_embed(session.guild, session.modules, self._channels(), saved=False),
        }

    def _channels(self) -> dict[str, int]:
        # Ne garde que les salons des modules encore activés.
        return {key: value for key, value in self.session.channels.items() if key in self.session.modules}

    @discord.ui.button(label="Modifier", emoji="◀️", style=discord.ButtonStyle.secondary)
    async def back(self, interaction: discord.Interaction, _button) -> None:
        from .modules import ModulesView

        await self.go_to(interaction, ModulesView(self.session))

    @discord.ui.button(label="Terminer", emoji="✅", style=discord.ButtonStyle.success)
    async def finish(self, interaction: discord.Interaction, _button) -> None:
        session = self.session
        channels = self._channels()

        await session.bot.guild_settings.save(session.guild.id, session.modules, channels)
        await audit(interaction, "settings.update", modules=session.modules,
                    channels={key: str(value) for key, value in channels.items()})

        embed = summary_embed(session.guild, session.modules, channels, saved=True)
        await interaction.response.edit_message(content=None, embed=embed, view=None)
        self.stop()

        # Les modules publient leurs messages permanents (aide, webtoons...) dans les salons choisis.
        session.bot.dispatch("guild_configured", session.guild)
