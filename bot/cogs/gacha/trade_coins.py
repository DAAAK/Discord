"""💰 du choix de l'échange (trade_builder.py) : fenêtre pour taper les pièces données en plus (0 : aucune).
Le solde est vérifié ici, puis encore au moment d'accepter (trade_gacha_cards)."""
import discord

from services.economy import coins
from services.i18n import t

MAX_COINS = 1_000_000_000


class CoinsModal(discord.ui.Modal):

    def __init__(self, builder):
        super().__init__(title=t(builder.language, "gacha.trade_coins_title")[:45], timeout=300)
        self.builder = builder
        self.amount = discord.ui.TextInput(label=t(builder.language, "gacha.trade_coins_label")[:45],
                                           default=str(builder.coins), max_length=10)
        self.add_item(self.amount)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        builder, text = self.builder, self.amount.value.replace(" ", "").strip()
        if not text.isdigit() or int(text) > MAX_COINS:
            await interaction.response.send_message(t(builder.language, "gacha.trade_coins_invalid"), ephemeral=True)
            return
        balance = await interaction.client.database.get_balance(interaction.guild_id, builder.proposer.id)
        if int(text) > balance:
            await interaction.response.send_message(
                t(builder.language, "economy.not_enough", balance=coins(balance, builder.economy)), ephemeral=True)
            return
        builder.coins = int(text)
        await builder._refresh(interaction)
