import discord
from discord import app_commands

from services.economy import coins
from services.i18n import t
from utils.checks import requires_permissions

MAX_AMOUNT = 1_000_000_000


class PayCommands:

    @app_commands.command(name="pay", description="Donne des pièces à un membre.")
    @app_commands.describe(membre="Le membre qui reçoit les pièces", montant="Nombre de pièces à donner")
    async def pay(self, interaction: discord.Interaction, membre: discord.Member,
                  montant: app_commands.Range[int, 1, MAX_AMOUNT]) -> None:
        guild_id, sender = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        options = await self.bot.guild_settings.options(guild_id, "economy")

        if membre.id == sender.id or membre.bot:
            await interaction.response.send_message(t(language, "economy.pay_invalid"), ephemeral=True)
            return

        left = await self.bot.database.transfer_coins(guild_id, sender.id, membre.id, montant)
        if left is None:
            balance = await self.bot.database.get_balance(guild_id, sender.id)
            await interaction.response.send_message(
                t(language, "economy.not_enough", balance=coins(balance, options)), ephemeral=True
            )
            return

        await interaction.response.send_message(
            t(language, "economy.pay_done", sender=sender.mention, receiver=membre.mention,
              amount=coins(montant, options), left=coins(left, options)),
            allowed_mentions=discord.AllowedMentions(users=[membre]),
        )

    @app_commands.command(name="add-coins", description="Ajoute des pièces à un membre.")
    @app_commands.describe(membre="Le membre qui reçoit les pièces", montant="Nombre de pièces à ajouter")
    @requires_permissions(manage_guild=True)
    async def add_coins(self, interaction: discord.Interaction, membre: discord.Member,
                        montant: app_commands.Range[int, 1, MAX_AMOUNT]) -> None:
        balance = await self.bot.database.add_coins(interaction.guild_id, membre.id, montant)
        await self._admin_done(interaction, membre, f"+{montant}", balance)

    @app_commands.command(name="remove-coins", description="Retire des pièces à un membre.")
    @app_commands.describe(membre="Le membre à qui retirer des pièces", montant="Nombre de pièces à retirer")
    @requires_permissions(manage_guild=True)
    async def remove_coins(self, interaction: discord.Interaction, membre: discord.Member,
                           montant: app_commands.Range[int, 1, MAX_AMOUNT]) -> None:
        current = await self.bot.database.get_balance(interaction.guild_id, membre.id)
        taken = min(current, montant)  # jamais en négatif
        balance = await self.bot.database.take_coins(interaction.guild_id, membre.id, taken) if taken else current
        await self._admin_done(interaction, membre, f"-{taken}", current - taken if balance is None else balance)

    @app_commands.command(name="reset-crime", description="Efface le crime perso d'un membre (affiche WANTED).")
    @app_commands.describe(membre="Le membre dont le crime est effacé")
    @requires_permissions(manage_guild=True)
    async def reset_crime(self, interaction: discord.Interaction, membre: discord.Member) -> None:
        await self.bot.database.set_crime(interaction.guild_id, membre.id, None)
        language = await self.bot.guild_settings.language(interaction.guild_id)
        await interaction.response.send_message(t(language, "economy.crime_reset", user=membre.mention), ephemeral=True)

    async def _admin_done(self, interaction: discord.Interaction, member: discord.Member, change: str,
                          balance: int) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        options = await self.bot.guild_settings.options(interaction.guild_id, "economy")
        await interaction.response.send_message(
            t(language, "economy.admin_done", user=member.mention, change=f"{change} {options['currencyEmoji']}",
              balance=coins(balance, options)),
            ephemeral=True,
        )
