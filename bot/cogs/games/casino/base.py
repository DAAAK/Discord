"""Partie de casino à boutons (blackjack, plus ou moins) : seul le joueur clique, la mise (déjà retirée)
est réglée une seule fois à la fin, puis le bouton « Rejouer » remplace les boutons du jeu."""
import discord

from services.bets import pay_back
from services.i18n import t

from cogs.games.replay import ReplayView

GAME_SECONDS = 120  # sans clic pendant 2 minutes, la partie se termine toute seule (on_timeout)


class CasinoView(discord.ui.View):

    def __init__(self, cog, interaction: discord.Interaction, bet: int, options: dict, language: str):
        super().__init__(timeout=GAME_SECONDS)
        self.cog, self.player, self.guild_id = cog, interaction.user, interaction.guild_id
        self.bet, self.first_bet, self.options, self.language = bet, bet, options, language
        self.message: discord.Message | None = None
        self.done = False

    def button(self, label: str, style: discord.ButtonStyle, callback, emoji: str | None = None,
               disabled: bool = False) -> discord.ui.Button:
        button = discord.ui.Button(label=label, style=style, emoji=emoji, disabled=disabled)

        async def clicked(interaction: discord.Interaction) -> None:
            if not self.done:
                await callback(interaction)
        button.callback = clicked
        self.add_item(button)
        return button

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.player.id:
            return True
        await interaction.response.send_message(t(self.language, "games.not_your_game"), ephemeral=True)
        return False

    async def show(self, interaction: discord.Interaction | None, embed: discord.Embed, view) -> None:
        """Met le message à jour : par la réponse au clic, ou directement (fin sans clic)."""
        files = self.files()
        extra = {"attachments": files} if files else {}  # image refaite à chaque coup (cartes du blackjack)
        if interaction is not None:
            await interaction.response.edit_message(embed=embed, view=view, **extra)
        elif self.message is not None:
            try:
                await self.message.edit(embed=embed, view=view, **extra)
            except discord.HTTPException:
                pass

    async def close(self, interaction: discord.Interaction | None, returned: int, command, result: str) -> None:
        """Rend `returned` pièces, affiche le résultat et le bouton Rejouer (relance avec la mise de départ)."""
        if self.done:
            return
        self.done = True
        self.stop()
        line = await pay_back(self.cog.bot, self.guild_id, self.player.id, self.bet, returned, self.options,
                              self.language, self.message.channel if self.message else None)
        replay = await ReplayView.create(self.cog, command, self.guild_id, mise=self.first_bet)
        await self.show(interaction, self.embed(f"{result}\n{line}"), replay)
        replay.message = self.message

    def embed(self, result: str | None = None) -> discord.Embed:
        raise NotImplementedError

    def files(self) -> list[discord.File]:
        """Images jointes au message (aucune par défaut)."""
        return []
