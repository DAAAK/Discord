import discord
from discord import app_commands

from services.economy import coins
from services.i18n import t

SOURCES = {"shop": "🛒", "gift": "🎁", "wheel": "🎡", "chest": "🗝️", "gacha": "🎴"}


def _when(moment) -> str:
    return f"<t:{int(moment.timestamp())}:R>"


def reserve_lines(wallet: dict, language: str) -> list[str]:
    """Objets en réserve (utilisés plus tard) : boucliers, /daily doublés, tours de roue, Double ou rien, lancers /gacha."""
    stock = [("shields", "🛡️", "economy.shields"), ("doubledailies", "📅", "economy.double_dailies"),
             ("spins", "🎡", "economy.spins"), ("doublewins", "🎲", "economy.double_wins"),
             ("gachatickets", "🎟️", "economy.gacha_tickets")]
    return [f"{emoji} {t(language, key)} × **{wallet[column]}**" for column, emoji, key in stock if wallet[column]]


def boost_lines(boosts: dict, language: str) -> list[str]:
    """Boosts en cours, avec leur fin."""
    return [t(language, f"economy.inv_boost_{kind}", multiplier=f"×{boost[0] / 100:g}", when=_when(boost[1]))
            for kind, boost in boosts.items() if boost]


def look_lines(perks: dict, badges: list[dict], language: str) -> list[str]:
    """Personnalisation achetée : couleur de pseudo, crime, affiche dorée, badges."""
    lines = []
    if perks["colorroleid"]:
        lines.append(t(language, "economy.inv_color", role=f"<@&{perks['colorroleid']}>"))
    if perks["crime"]:
        lines.append(t(language, "economy.inv_crime", crime=perks["crime"]))
    if perks["goldposter"]:
        lines.append(t(language, "economy.inv_gold"))
    if badges:
        lines.append(" ".join(f"{badge['emoji']} {badge['name']}" for badge in badges))
    return lines


class InventoryCommand:

    @app_commands.command(name="inventory", description="Tout ce que tu as : objets en réserve, boosts, personnalisation et derniers gains.")
    @app_commands.describe(membre="Le membre dont tu veux voir l'inventaire (vide : toi)")
    async def inventory(self, interaction: discord.Interaction, membre: discord.Member | None = None) -> None:
        member, guild_id, database = membre or interaction.user, interaction.guild_id, self.bot.database
        language = await self.bot.guild_settings.language(guild_id)
        options = await self.bot.guild_settings.options(guild_id, "economy")
        wallet = await database.get_wallet(guild_id, member.id)

        embed = discord.Embed(title=t(language, "economy.inv_title", name=member.display_name), color=0xF1C40F,
                              description=t(language, "economy.inv_balance", balance=coins(wallet["balance"], options)))
        embed.set_thumbnail(url=member.display_avatar.url)
        sections = [
            ("economy.inv_reserve", reserve_lines(wallet, language)),
            ("economy.inv_boosts", boost_lines(await database.get_boosts(guild_id, member.id), language)),
            ("economy.inv_look", look_lines(await database.get_perks(guild_id, member.id),
                                            await database.get_badges(guild_id, member.id), language)),
            ("economy.inv_history", [f"{SOURCES.get(r['source'], '•')} {r['text']} · {_when(r['createdat'])}"
                                     for r in await database.get_rewards(guild_id, member.id)]),
        ]
        for title, lines in sections:
            embed.add_field(name=t(language, title), value="\n".join(lines)[:1024] or t(language, "economy.inv_none"),
                            inline=False)
        embed.set_footer(text=t(language, "economy.inv_footer"))
        await interaction.response.send_message(embed=embed, allowed_mentions=discord.AllowedMentions.none())
