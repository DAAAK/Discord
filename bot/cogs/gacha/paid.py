"""Gacha payé en pièces (module Économie) : tirer sans attendre la fin du délai, ou un tirage premium
garanti Rare ou mieux. Prix réglables sur le site (onglet Économie)."""
import discord
from discord import app_commands

from services.economy import coins, economy_options, place_bet
from services.i18n import t
from utils.checks import channel_only

from .rarity import roll_rarity, roll_rarity_at_least

PREMIUM_FLOOR = "rare"


class SkipCooldownView(discord.ui.View):
    """Bouton sous « prochain tirage dans … » : payer pour tirer tout de suite."""

    def __init__(self, cog, member: discord.Member, cooldown: int, price: int, label: str):
        super().__init__(timeout=120)
        self.cog, self.member, self.cooldown, self.price = cog, member, cooldown, price
        button = discord.ui.Button(label=label, emoji="🪙", style=discord.ButtonStyle.success)
        button.callback = self._skip
        self.add_item(button)

    @classmethod
    async def create(cls, cog, member: discord.Member, cooldown: int) -> "SkipCooldownView | None":
        options = await economy_options(cog.bot, member.guild.id)
        if not options or options["gachaSkipPrice"] <= 0:
            return None
        language = await cog.bot.guild_settings.language(member.guild.id)
        label = t(language, "gacha.skip_button", price=coins(options["gachaSkipPrice"], options))
        return cls(cog, member, cooldown, options["gachaSkipPrice"], label)

    async def _skip(self, interaction: discord.Interaction) -> None:
        database, guild_id = self.cog.bot.database, interaction.guild_id
        if await place_bet(self.cog.bot, interaction, self.price, capped=False) is None:
            return

        self.stop()
        await interaction.response.edit_message(view=None)
        await database.force_gacha_roll(guild_id, self.member.id)

        if not await self.cog.roll_for_claim(interaction, roll_rarity(), self.cooldown):  # AniList : remboursé
            await database.add_coins(guild_id, self.member.id, self.price)
            await database.release_gacha_roll(guild_id, self.member.id)


class GachaPremiumCommand:

    @app_commands.command(name="gacha-premium", description="Tirage payé en pièces : Rare ou mieux garanti, sans délai.")
    @channel_only("gacha")
    async def gacha_premium(self, interaction: discord.Interaction) -> None:
        options = await economy_options(self.bot, interaction.guild_id)
        price = options["gachaPremiumPrice"] if options else 0

        if price <= 0:  # économie désactivée, ou tirage premium désactivé (prix 0)
            language = await self.bot.guild_settings.language(interaction.guild_id)
            await interaction.response.send_message(t(language, "gacha.premium_off"), ephemeral=True)
            return
        if await place_bet(self.bot, interaction, price, capped=False) is None:
            return

        await interaction.response.defer()
        if not await self.draw(interaction, roll_rarity_at_least(PREMIUM_FLOOR), None):
            await self.bot.database.add_coins(interaction.guild_id, interaction.user.id, price)
