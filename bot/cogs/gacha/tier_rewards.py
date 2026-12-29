"""Prime d'un palier de collection (une fois par membre, anime et palier) : pièces, lancers /gacha gratuits et tours
de roue, annoncés dans le salon avec le nouveau titre et les bonus gagnés. Vérifié en même temps que les trios
(après chaque claim, tirage, fusion, échange ou achat au marché)."""
import discord

from services.economy import coins, economy_options
from services.i18n import t
from services.quests import track

from .tiers import TIERS, bonus, gacha_options, option_key, tier_label, title


def bonus_lines(language: str, options: dict, tier: dict) -> list[str]:
    """Les bonus du palier, une ligne par bonus actif (« 🎯 +15 % de chances au /gacha »)."""
    lines = []
    for name, key in (("Affinity", "tiers.affinity"), ("Priority", "tiers.priority"), ("Royalty", "tiers.royalty"),
                      ("FusionAnime", "tiers.fusion_anime"), ("FusionJump", "tiers.fusion_jump"),
                      ("ClaimCut", "tiers.claim_cut"), ("Quiz", "tiers.quiz")):
        if value := bonus(options, tier, name):
            lines.append(t(language, key, value=value))
    return lines


async def check_tiers(bot, member: discord.Member, channel) -> None:
    """Récompense les paliers que le membre vient d'atteindre."""
    guild_id = member.guild.id
    options = await gacha_options(bot, guild_id)
    reached = await bot.database.gacha_tiers_reached(guild_id, member.id)
    for anime, count in await bot.database.gacha_anime_counts(guild_id, member.id):
        for tier in TIERS:
            needed = options.get(option_key(tier, "Count"), 0)
            if needed <= 0 or count < needed or (anime, tier["key"]) in reached:
                continue
            if await bot.database.record_gacha_tier(guild_id, member.id, anime, tier["key"]):
                await reward_tier(bot, member, channel, anime, tier, count, options)


async def reward_tier(bot, member: discord.Member, channel, anime: str, tier: dict, count: int, options: dict) -> None:
    guild_id, database = member.guild.id, bot.database
    language = await bot.guild_settings.language(guild_id)
    gifts = []
    economy = await economy_options(bot, guild_id)
    if economy and (amount := bonus(options, tier, "Coins")):
        await database.add_coins(guild_id, member.id, amount)
        gifts.append(f"+{coins(amount, economy)}")
    if tickets := bonus(options, tier, "Tickets"):
        await database.add_gacha_tickets(guild_id, member.id, tickets)
        gifts.append(t(language, "tiers.gift_tickets", count=tickets))
    if economy and (spins := bonus(options, tier, "Spins")):
        await database.add_spins(guild_id, member.id, spins)
        gifts.append(t(language, "tiers.gift_spins", count=spins))
    await track(bot, guild_id, member.id, "anime_tier", 1, channel)

    lines = [t(language, "tiers.reached", user=member.mention, tier=tier_label(language, tier), anime=anime, count=count),
             t(language, "tiers.title", title=title(language, tier, anime))]
    if gifts:
        lines.append("🎁 " + " · ".join(gifts))
    if perks := bonus_lines(language, options, tier):
        lines.append(t(language, "tiers.perks", anime=anime) + "\n" + "\n".join(perks))
    if channel is not None:
        cover = await database.get_gacha_anime(anime)
        embed = discord.Embed(description="\n".join(lines), color=0xF1C40F)
        if cover and cover.get("cover"):
            embed.set_thumbnail(url=cover["cover"])
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions(users=[member]))
