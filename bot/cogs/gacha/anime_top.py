"""/top-anime [anime] : les plus gros collectionneurs d'un anime (palier de chacun, 👑 pour le n°1), ou sans anime
les n°1 de chaque anime du serveur."""
import discord
from discord import app_commands

from services.i18n import t

from .tier_badges import crown_minimum
from .tiers import CROWN, TIERS, gacha_options, option_key, tier_for, tier_label
from .top import rank

SHOWN = 15


async def server_animes(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Les animes collectionnés sur le serveur, les plus fournis d'abord."""
    typed = current.strip().lower()
    animes = await interaction.client.database.gacha_server_animes(interaction.guild_id)
    return [app_commands.Choice(name=f"{anime} ({count})"[:100], value=anime[:100])
            for anime, count in animes if typed in anime.lower()][:25]


class GachaAnimeTopCommand:

    @app_commands.command(name="top-anime", description="Les plus gros collectionneurs d'un anime (ou les n°1 de chaque anime).")
    @app_commands.describe(anime="Un anime collectionné sur le serveur (vide : le n°1 de chaque anime)")
    @app_commands.autocomplete(anime=server_animes)
    async def top_anime(self, interaction: discord.Interaction, anime: str | None = None) -> None:
        guild_id, database = interaction.guild_id, self.bot.database
        language = await self.bot.guild_settings.language(guild_id)
        options = await gacha_options(self.bot, guild_id)

        def tier_text(count: int) -> str:
            tier = tier_for(count, options)
            return f" · {tier_label(language, tier)}" if tier else ""

        if anime:
            collectors = await database.gacha_anime_collectors(guild_id, anime.strip(), SHOWN)
            lines = [t(language, "tiers.top_line", rank=rank(i), user=f"<@{user}>", count=count, tier=tier_text(count))
                     + (f" {CROWN}" if i == 0 and count >= crown_minimum(options) else "")
                     for i, (user, count) in enumerate(collectors)]
            title = t(language, "tiers.top_title", anime=anime.strip())
        else:
            leaders = await database.gacha_anime_leaders(guild_id, crown_minimum(options))
            ordered = sorted(leaders.items(), key=lambda item: (-item[1][1], item[0]))[:25]
            lines = [t(language, "tiers.leader_line", anime=name, user=f"<@{user}>", count=count, tier=tier_text(count))
                     for name, (user, count) in ordered]
            title = t(language, "tiers.leaders_title")
        embed = discord.Embed(title=title, color=0xF1C40F, description="\n".join(lines) or t(language, "gacha.top_empty"))
        embed.set_footer(text=" · ".join(f"{tier['emoji']} {options.get(option_key(tier, 'Count'), 0)}"
                                         for tier in TIERS if options.get(option_key(tier, "Count"), 0) > 0))
        await interaction.response.send_message(embed=embed, allowed_mentions=discord.AllowedMentions.none())
