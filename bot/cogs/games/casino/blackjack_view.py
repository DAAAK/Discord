"""Partie de blackjack : Tirer, Rester ou Doubler ; le croupier tire jusqu'à 17. Les cartes sont dessinées
(services/images/playing_cards.py) : l'image de la table est refaite à chaque carte posée."""
import discord

from services.economy import coins
from services.i18n import t
from services.images.playing_cards import blackjack_table

from .base import CasinoView
from .cards import draw, hand_label, hand_value

DEALER_STANDS = 17
IMAGE = "blackjack.png"


class BlackjackView(CasinoView):

    def __init__(self, cog, interaction: discord.Interaction, bet: int, options: dict, language: str):
        super().__init__(cog, interaction, bet, options, language)
        self.hand, self.dealer = [draw(), draw()], [draw(), draw()]
        self.button(t(language, "games.bj_hit"), discord.ButtonStyle.primary, self.hit, "➕")
        self.button(t(language, "games.bj_stand"), discord.ButtonStyle.secondary, self.finish, "✋")
        self.double_button = self.button(t(language, "games.bj_double"), discord.ButtonStyle.success, self.double, "💰")

    def embed(self, result: str | None = None) -> discord.Embed:
        embed = discord.Embed(title="🃏 Blackjack", color=0x2ECC71,
                              description=t(self.language, "games.bj_bet", amount=coins(self.bet, self.options)))
        embed.set_image(url=f"attachment://{IMAGE}")
        if result:
            embed.description += f"\n\n{result}"
        return embed

    def files(self) -> list[discord.File]:
        """La table : la 2e carte du croupier reste face cachée jusqu'à la fin."""
        dealer = self.dealer if self.done else self.dealer[:1]
        dealer_value = hand_value(self.dealer) if self.done else "?"
        image = blackjack_table(dealer, 0 if self.done else 1, self.hand,
                                t(self.language, "games.bj_dealer", value=dealer_value),
                                t(self.language, "games.bj_you", value=hand_value(self.hand) if self.done else hand_label(self.hand)))
        return [discord.File(image, filename=IMAGE)]

    async def hit(self, interaction: discord.Interaction | None) -> None:
        self.hand.append(draw())
        if hand_value(self.hand) >= 21:  # dépassé, ou 21 : rien de mieux à faire
            await self.finish(interaction)
            return
        self.remove_item(self.double_button)  # on ne double qu'avec les deux premières cartes
        await self.show(interaction, self.embed(), self)

    async def double(self, interaction: discord.Interaction) -> None:
        if len(self.hand) != 2:
            return
        if await self.cog.bot.database.take_coins(self.guild_id, self.player.id, self.bet) is None:
            balance = await self.cog.bot.database.get_balance(self.guild_id, self.player.id)
            await interaction.response.send_message(
                t(self.language, "economy.not_enough", balance=coins(balance, self.options)), ephemeral=True)
            return
        self.bet *= 2
        self.hand.append(draw())  # une seule carte, puis le croupier joue
        await self.finish(interaction)

    async def finish(self, interaction: discord.Interaction | None) -> None:
        key, returned = self.outcome()
        gain = f"{self.options['blackjackBonus'] / 100:g}".replace(".", ",")
        await self.close(interaction, returned, self.cog.blackjack, t(self.language, key, gain=gain))

    def outcome(self) -> tuple[str, int]:
        """(texte du résultat, pièces rendues). Le croupier ne joue pas si le joueur a dépassé 21."""
        player, natural = hand_value(self.hand), hand_value(self.hand) == 21 and len(self.hand) == 2
        if player <= 21 and not natural:
            while hand_value(self.dealer) < DEALER_STANDS:
                self.dealer.append(draw())
        dealer = hand_value(self.dealer)
        dealer_natural = dealer == 21 and len(self.dealer) == 2

        if player > 21:
            return "games.bj_bust", 0
        if natural:
            return ("games.bj_push", self.bet) if dealer_natural else ("games.bj_blackjack", self.bet * self.options["blackjackBonus"] // 100)
        if dealer > 21:
            return "games.bj_dealer_bust", self.bet * 2
        if dealer_natural or dealer > player:
            return "games.bj_lose", 0
        return ("games.bj_push", self.bet) if dealer == player else ("games.bj_win", self.bet * 2)

    async def on_timeout(self) -> None:
        await self.finish(None)  # sans réponse : il reste sur sa main
