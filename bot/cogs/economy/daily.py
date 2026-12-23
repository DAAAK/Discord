import discord
from discord import app_commands

from services.economy import coins
from services.gods import god_bonus, god_line
from services.i18n import t
from services.quests import track


class DailyCommand:

    @app_commands.command(name="daily", description="Récupère tes pièces du jour (bonus si tu reviens chaque jour).")
    async def daily(self, interaction: discord.Interaction) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        options = await self.bot.guild_settings.options(guild_id, "economy")

        result = await self.bot.database.claim_daily(
            guild_id, member.id, options["dailyAmount"], options["streakBonus"], options["streakMax"]
        )

        if not isinstance(result, tuple):  # déjà pris : l'heure du prochain
            when = f"<t:{int(result.timestamp())}:R>"
            await interaction.response.send_message(t(language, "economy.daily_wait", when=when), ephemeral=True)
            return

        gained, streak, balance, shield, doubled = result
        blessing = gained * await god_bonus(self.bot, guild_id, member.id, "daily") // 100  # Eniripsa (/dieu)
        if blessing:
            balance = await self.bot.database.add_coins(guild_id, member.id, blessing)
        embed = discord.Embed(
            title=t(language, "economy.daily_title"),
            description=t(language, "economy.daily_done", user=member.mention, amount=coins(gained, options)),
            color=0xF1C40F,
        )
        embed.add_field(name=t(language, "economy.streak"), value=t(language, "economy.streak_days", days=streak))
        embed.add_field(name=t(language, "economy.balance"), value=coins(balance, options))
        if blessing:
            embed.add_field(name="\u200b", inline=False, value=god_line(language, "eniripsa", t(
                language, "economy.gained", amount=coins(blessing, options))).strip())
        if shield:
            embed.add_field(name="\u200b", value=t(language, "economy.shield_used"), inline=False)
        if doubled:
            embed.add_field(name="\u200b", value=t(language, "economy.daily_doubled"), inline=False)
        if streak < options["streakMax"] and options["streakBonus"] > 0:
            embed.set_footer(text=t(language, "economy.streak_hint", bonus=options["streakBonus"],
                                    max=options["streakMax"]))

        await interaction.response.send_message(embed=embed)
        await track(self.bot, guild_id, member.id, "daily", 1, interaction.channel)
