"""Bouton « Rejouer » sous la fin d'une partie : relance la même commande, avec les mêmes options,
pour la personne qui clique (pas besoin de retaper la commande)."""
import discord
from discord import app_commands

from services.i18n import t

REPLAY_SECONDS = 900  # le bouton disparaît après 15 minutes


class ReplayView(discord.ui.View):

    def __init__(self, cog, command: app_commands.Command, language: str, **params):
        super().__init__(timeout=REPLAY_SECONDS)
        self.cog, self.command, self.params, self.language = cog, command, params, language
        self.message: discord.Message | None = None
        self.used = False

        button = discord.ui.Button(label=t(language, "games.replay"), emoji="🔁", style=discord.ButtonStyle.primary)
        button.callback = self._replay
        self.add_item(button)

    @classmethod
    async def create(cls, cog, command: app_commands.Command, guild_id: int, **params) -> "ReplayView":
        return cls(cog, command, await cog.bot.guild_settings.language(guild_id), **params)

    async def _replay(self, interaction: discord.Interaction) -> None:
        if self.used:  # deux clics en même temps : une seule nouvelle partie
            await interaction.response.send_message(t(self.language, "games.replay_used"), ephemeral=True)
            return

        self.used = True
        self.stop()
        try:
            await interaction.message.edit(view=None)
        except discord.HTTPException:
            pass

        # Même code que la commande ; les vérifications (salon, partie en cours…) sont refaites dedans
        await self.command.callback(self.cog, interaction, **self.params)

    async def on_timeout(self) -> None:
        if self.message is not None and not self.used:
            try:
                await self.message.edit(view=None)
            except discord.HTTPException:
                pass
