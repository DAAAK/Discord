"""/quetes [membre] : les quêtes du jour et de la semaine, avec l'avancée du membre et les récompenses."""
import discord
from discord import app_commands

from services.economy import coins, economy_options
from services.i18n import t
from services.quests import current_quests
from services.quests.catalog import target
from services.quests.rewards import label
from utils.checks import channel_only

BAR = 8


def bar(progress: int, goal: int) -> str:
    filled = min(BAR, progress * BAR // goal) if goal else BAR
    return "▰" * filled + "▱" * (BAR - filled)


async def rewards_text(bot, guild_id: int, language: str) -> str:
    """« Jour : +50 🪙 · +50 XP chacune, les 3 : +100 🪙 • Semaine : +300 🪙 · +250 XP chacune »"""
    options = await bot.guild_settings.options(guild_id, "quests")
    economy = await economy_options(bot, guild_id)
    xp_on = await bot.guild_settings.is_enabled(guild_id, "xp")

    def reward(amount: int, xp: int) -> str:
        parts = ([f"+{coins(amount, economy)}"] if economy and amount else []) + ([f"+{xp} XP"] if xp_on and xp else [])
        return " · ".join(parts) or "—"
    bonus = coins(options["bonusCoins"], economy) if economy and options["bonusCoins"] else None
    return t(language, "quests.rewards", daily=reward(options["dailyCoins"], options["dailyXp"]),
             weekly=reward(options["weeklyCoins"], options["weeklyXp"])) + \
        ("\n" + t(language, "quests.rewards_bonus", bonus=bonus) if bonus else "")


async def quests_embed(bot, guild_id: int, member: discord.Member, language: str) -> discord.Embed | None:
    current = await current_quests(bot, guild_id)
    if not current:
        return None
    progress = await bot.database.quest_progress(guild_id, member.id, [period.key for period, _ in current])
    embed = discord.Embed(title=t(language, "quests.title", name=member.display_name), color=0x5865F2)
    for period, quests in current:
        lines = []
        for quest in quests:
            goal = target(quest, period.scope)
            done_count, done = progress.get((period.key, quest.key), (0, False))
            mark = "✅" if done else "⬜"
            lines.append(f"{mark} {label(language, quest, period.scope)}\n`{bar(done_count, goal)}` {done_count}/{goal}")
        name = t(language, f"quests.{period.scope}", when=f"<t:{int(period.ends.timestamp())}:R>")
        embed.add_field(name=name, value="\n".join(lines) or "—", inline=False)
    embed.add_field(name=t(language, "quests.rewards_title"), value=await rewards_text(bot, guild_id, language), inline=False)
    embed.set_thumbnail(url=member.display_avatar.url)
    return embed


class QuestsCommand:

    @app_commands.command(name="quetes", description="Tes quêtes du jour et de la semaine : avancée et récompenses.")
    @app_commands.describe(membre="Voir les quêtes d'un autre membre")
    @app_commands.guild_only()
    @channel_only("quests")
    async def quetes(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        embed = await quests_embed(self.bot, interaction.guild_id, membre or interaction.user, language)
        if embed is None:
            await interaction.response.send_message(t(language, "quests.disabled"), ephemeral=True)
            return
        await interaction.response.send_message(embed=embed)
