"""Pièces d'un duel Pierre-Papier-Ciseaux : mise de chacun (le gagnant prend tout), ou gain de victoire."""
import discord

from services.economy import coins, reward_game
from services.game_gain import game_gain_line
from services.i18n import t
from services.xp.games import reward_game_xp, xp_text


class RPSStakesMixin:

    async def take_opponent_bet(self, interaction: discord.Interaction) -> bool:
        """Retire la mise de l'adversaire quand il joue ; False (avec un message) s'il n'a pas assez."""
        if not self.bet:
            return True
        if await self.cog.bot.database.take_coins(interaction.guild_id, self.opponent.id, self.bet) is not None:
            return True

        language = await self.cog.bot.guild_settings.language(interaction.guild_id)
        balance = await self.cog.bot.database.get_balance(interaction.guild_id, self.opponent.id)
        await interaction.response.send_message(
            t(language, "economy.not_enough", balance=coins(balance, self.options)), ephemeral=True
        )
        return False

    async def pay_stakes(self, guild_id: int, winner: str, language: str, channel=None) -> str:
        """Après le duel : ligne à ajouter au résultat (mises gagnées ou rendues, gain de victoire, XP)."""
        database = self.cog.bot.database
        if self.bet and winner == "draw":
            for player in (self.challenger, self.opponent):
                await database.add_coins(guild_id, player.id, self.bet)
            return t(language, "economy.duel_refunded", amount=coins(self.bet, self.options))

        if winner == "draw":
            return ""
        player = self.challenger if winner == "challenger" else self.opponent
        xp = xp_text(language, await reward_game_xp(self.cog.bot, player, "rpsXp", channel))
        if self.bet:
            balance = await database.add_coins(guild_id, player.id, self.bet * 2)
            won = t(language, "economy.duel_won", user=player.mention, returned=coins(self.bet * 2, self.options),
                    amount=coins(self.bet, self.options), balance=coins(balance, self.options))
        else:
            gained, options = await reward_game(self.cog.bot, player, "rpsWin")
            won = await game_gain_line(self.cog.bot, player, language, gained, options, "rpsWin")
        return " ".join(part for part in (won, xp) if part)

    async def refund_challenger(self) -> None:
        """Défi expiré : le challenger récupère sa mise."""
        if self.bet:
            await self.cog.bot.database.add_coins(self.challenger.guild.id, self.challenger.id, self.bet)
