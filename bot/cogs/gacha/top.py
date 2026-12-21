import discord
from discord import app_commands

from services.i18n import t

from .rarity import RARITIES

POINTS = {rarity.key: rarity.points for rarity in RARITIES}
MEDALS = ["🥇", "🥈", "🥉"]


def rank(index: int) -> str:
    return MEDALS[index] if index < len(MEDALS) else f"`{index + 1}.`"


class GachaTopCommand:

    @app_commands.command(name="top-gacha", description="Classement des collections : valeur (rareté) ou trios légendaires.")
    @app_commands.describe(classement="Valeur de collection (points de rareté) ou trios légendaires réunis")
    @app_commands.choices(classement=[app_commands.Choice(name="Valeur de collection", value="value"),
                                      app_commands.Choice(name="Trios légendaires", value="trios")])
    async def top_gacha(self, interaction: discord.Interaction,
                        classement: app_commands.Choice[str] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        kind = classement.value if classement else "value"

        if kind == "trios":
            rows = await self.bot.database.gacha_trio_ranking(interaction.guild_id)
            lines = [t(language, "gacha.top_trios_line", rank=rank(i), user=f"<@{row['userid']}>", count=row["trios"],
                       animes=", ".join(row["animes"][:3]) + ("…" if len(row["animes"]) > 3 else ""))
                     for i, row in enumerate(rows)]
        else:
            rows = await self.bot.database.gacha_value_ranking(interaction.guild_id, POINTS)
            lines = [t(language, "gacha.top_value_line", rank=rank(i), user=f"<@{row['userid']}>", value=row["value"],
                       cards=row["cards"]) for i, row in enumerate(rows)]

        embed = discord.Embed(title=t(language, f"gacha.top_{kind}_title"), color=0xF5A524,
                              description="\n".join(lines) or t(language, "gacha.top_empty"))
        if kind == "value":
            embed.set_footer(text=" · ".join(f"{r.emoji} {r.points}" for r in RARITIES))
        await interaction.response.send_message(embed=embed, allowed_mentions=discord.AllowedMentions.none())
