"""/draft @membre : le défi attend la réponse de l'adversaire (60 s). Il accepte (sa mise est retirée à ce moment)
et la partie commence dans le même message ; refusé ou expiré, la mise du challenger lui est rendue."""
import discord

from services.economy import coins
from services.i18n import t

from .rules import Draft
from .view import DraftView

CHALLENGE_SECONDS = 60


class DraftChallengeView(discord.ui.View):

    def __init__(self, cog, challenger: discord.Member, opponent: discord.Member, pool: list, language: str,
                 bet: int | None, options: dict | None, weights: dict[str, float] | None = None):
        super().__init__(timeout=CHALLENGE_SECONDS)
        self.cog, self.challenger, self.opponent, self.pool = cog, challenger, opponent, pool
        self.language, self.bet, self.options, self.weights = language, bet, options, weights
        self.message: discord.Message | None = None
        self.answered = False
        for label, style, callback in (("draft.accept", discord.ButtonStyle.success, self._accept),
                                       ("draft.decline", discord.ButtonStyle.danger, self._decline)):
            button = discord.ui.Button(label=t(language, label), style=style)
            button.callback = callback
            self.add_item(button)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id in (self.challenger.id, self.opponent.id):
            return True
        await interaction.response.send_message(t(self.language, "games.not_your_game"), ephemeral=True)
        return False

    async def _accept(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.opponent.id:  # le challenger ne peut qu'annuler
            await interaction.response.send_message(t(self.language, "draft.wait_opponent"), ephemeral=True)
            return
        database = self.cog.bot.database
        if self.bet and await database.take_coins(interaction.guild_id, self.opponent.id, self.bet) is None:
            balance = await database.get_balance(interaction.guild_id, self.opponent.id)
            await interaction.response.send_message(
                t(self.language, "economy.not_enough", balance=coins(balance, self.options)), ephemeral=True)
            return
        if self.answered:
            return
        self.answered = True
        self.stop()
        members = {self.challenger.id: self.challenger, self.opponent.id: self.opponent}
        game = DraftView(self.cog, Draft(self.pool, [self.challenger.id, self.opponent.id], weights=self.weights), members,
                         self.language, self.bet, self.options)
        await interaction.response.edit_message(content=None, embed=game.embed(), view=game)
        game.message = self.message

    async def _decline(self, interaction: discord.Interaction) -> None:
        key = "draft.cancelled" if interaction.user.id == self.challenger.id else "draft.declined"
        await self._close(t(self.language, key, user=interaction.user.mention), interaction)

    async def on_timeout(self) -> None:
        await self._close(t(self.language, "draft.expired"), None)

    async def _close(self, text: str, interaction: discord.Interaction | None) -> None:
        if self.answered:
            return
        self.answered = True
        self.stop()
        if self.bet:
            await self.cog.bot.database.add_coins(self.challenger.guild.id, self.challenger.id, self.bet)
            text += "\n" + t(self.language, "draft.refunded", amount=coins(self.bet, self.options))
        embed = discord.Embed(title=t(self.language, "draft.title"), description=text, color=discord.Color.dark_grey())
        if interaction is not None:
            await interaction.response.edit_message(embed=embed, view=None)
        elif self.message is not None:
            try:
                await self.message.edit(embed=embed, view=None)
            except discord.HTTPException:
                pass
