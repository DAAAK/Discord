import discord
from discord import app_commands

from services.economy import coins
from services.i18n import t

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


class WalletCommands:

    @app_commands.command(name="balance", description="Affiche ton solde de pièces (ou celui d'un membre).")
    @app_commands.describe(membre="Le membre dont tu veux voir le solde (vide : toi)")
    async def balance(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        member = membre or interaction.user
        language = await self.bot.guild_settings.language(interaction.guild_id)
        options = await self.bot.guild_settings.options(interaction.guild_id, "economy")
        wallet = await self.bot.database.get_wallet(interaction.guild_id, member.id)

        embed = discord.Embed(title=f"{options['currencyEmoji']} {member.display_name}", color=0xF1C40F)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name=t(language, "economy.balance"), value=f"**{coins(wallet['balance'], options)}**")
        embed.add_field(name=t(language, "economy.rank"), value=f"#{wallet['rank']}" if wallet["rank"] else "—")
        embed.add_field(name=t(language, "economy.streak"), value=t(language, "economy.streak_days", days=wallet["streak"]))
        if wallet["shields"]:
            embed.add_field(name=t(language, "economy.shields"), value=f"🛡️ × {wallet['shields']}")
        if wallet["doubledailies"]:
            embed.add_field(name=t(language, "economy.double_dailies"), value=f"📅 × {wallet['doubledailies']}")
        if wallet["spins"]:
            embed.add_field(name=t(language, "economy.spins"), value=f"🎡 × {wallet['spins']}")
        if wallet["doublewins"]:
            embed.add_field(name=t(language, "economy.double_wins"), value=f"🎲 × {wallet['doublewins']}")
        badges = await self.bot.database.get_badges(interaction.guild_id, member.id)
        if badges:
            embed.add_field(name=t(language, "economy.badges"), inline=False,
                            value=" ".join(f"{b['emoji']} {b['name']}" for b in badges)[:1024])

        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="richest", description="Classement des membres les plus riches du serveur.")
    async def richest(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        language = await self.bot.guild_settings.language(guild.id)
        options = await self.bot.guild_settings.options(guild.id, "economy")

        # Top 10 des membres encore présents (sans les bots)
        lines = []
        for user_id, balance in await self.bot.database.get_richest(guild.id):
            member = guild.get_member(user_id)
            if member is None or member.bot:
                continue
            position = len(lines) + 1
            lines.append(f"{MEDALS.get(position, f'`#{position}`')} **{member.display_name}** — {coins(balance, options)}")
            if len(lines) >= 10:
                break

        embed = discord.Embed(title=t(language, "economy.richest_title", name=options["currencyName"]),
                              description="\n".join(lines) or t(language, "economy.richest_empty"), color=0xF1C40F)
        embed.set_footer(text=f"{guild.name} • Top 10")
        await interaction.response.send_message(embed=embed)
