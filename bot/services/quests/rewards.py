"""Récompense d'une quête finie (pièces et XP réglées sur le site), bonus quand les 3 quêtes du jour sont
faites, et annonce dans le salon des quêtes (ou là où la quête a été finie)."""
import discord

from services.economy import coins, economy_options
from services.i18n import t

from .catalog import Period, Quest, target

BONUS = "_bonus"  # fausse quête : le bonus des 3 quêtes du jour n'est donné qu'une fois


def text(language: str, quest: Quest, scope: str) -> str:
    """Le texte de la quête (shared/quests.json), objectif compris."""
    return (quest.text.get(language) or quest.text["fr"]).replace("{target}", str(target(quest, scope)))


def label(language: str, quest: Quest, scope: str) -> str:
    return f"{quest.emoji} {text(language, quest, scope)}"


async def give(bot, guild_id: int, user_id: int, amount: int, xp: int, channel) -> str:
    """Donne les pièces (économie active) et l'XP (module XP actif). Retourne « +50 🪙 · +50 XP »."""
    parts = []
    economy = await economy_options(bot, guild_id)
    if economy and amount > 0:
        await bot.database.add_coins(guild_id, user_id, amount)
        parts.append(f"+{coins(amount, economy)}")
    guild = bot.get_guild(guild_id)
    member = guild.get_member(user_id) if guild else None
    if member and xp > 0 and await bot.guild_settings.is_enabled(guild_id, "xp"):
        leveled_up, level, total = await bot.database.add_xp(guild_id, user_id, member.display_name, xp)
        parts.append(f"+{xp} XP")
        if leveled_up:
            await bot.xp_service.send_level_up(member, level, total, channel)
    return " · ".join(parts)


async def complete(bot, guild_id: int, user_id: int, period: Period, quest: Quest, quests: list[Quest], channel) -> None:
    options = await bot.guild_settings.options(guild_id, "quests")
    language = await bot.guild_settings.language(guild_id)
    daily = period.scope == "daily"
    won = await give(bot, guild_id, user_id, options["dailyCoins" if daily else "weeklyCoins"],
                     options["dailyXp" if daily else "weeklyXp"], channel)
    lines = [t(language, f"quests.done_{period.scope}", user=f"<@{user_id}>", quest=label(language, quest, period.scope))
             + (f" **{won}**" if won else "")]

    if daily and options["bonusCoins"] > 0:
        progress = await bot.database.quest_progress(guild_id, user_id, [period.key])
        if all(progress.get((period.key, other.key), (0, False))[1] for other in quests) and \
                await bot.database.advance_quest(guild_id, user_id, period.key, BONUS, 1, 1):
            bonus = await give(bot, guild_id, user_id, options["bonusCoins"], 0, channel)
            if bonus:
                lines.append(t(language, "quests.all_done", user=f"<@{user_id}>", bonus=bonus))

    await announce(bot, guild_id, channel, "\n".join(lines))


async def announce(bot, guild_id: int, channel, text: str) -> None:
    channel_id = await bot.guild_settings.channel_for(guild_id, "quests")
    target_channel = bot.get_channel(channel_id) if channel_id else channel
    if target_channel is None:
        return
    try:
        await target_channel.send(text, allowed_mentions=discord.AllowedMentions(users=True))
    except discord.HTTPException:
        pass
