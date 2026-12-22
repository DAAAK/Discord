"""/dieu : devenir disciple d'un des Douze. Chaque dieu donne un bonus dans les jeux du bot
(services/gods.py) ; les pourcentages et le délai entre deux changements se règlent sur le site."""
import discord
from discord import app_commands

from services.gods import BY_KEY, GODS, follower_god, option_key
from services.i18n import t


def god_name(language: str, key: str) -> str:
    return t(language, f"gods.name_{key}")


def power_text(language: str, key: str, options: dict) -> str:
    return t(language, f"gods.power_{BY_KEY[key].power}", percent=options.get(option_key(key), 0))


class GodPicker(discord.ui.View):
    """Menu des Douze, pour la personne qui a tapé /dieu."""

    def __init__(self, cog, user_id: int, language: str, options: dict):
        super().__init__(timeout=180)
        self.cog, self.user_id, self.language, self.options = cog, user_id, language, options
        menu = discord.ui.Select(placeholder=t(language, "gods.pick"), options=[
            discord.SelectOption(label=god_name(language, god.key), value=god.key, emoji=god.emoji,
                                 description=power_text(language, god.key, options)[:100])
            for god in GODS
        ])
        menu.callback = self.chosen
        self.add_item(menu)

    async def chosen(self, interaction: discord.Interaction) -> None:
        key, language = interaction.data["values"][0], self.language
        bot = self.cog.bot
        wait = await bot.database.choose_god(interaction.guild_id, self.user_id, key, self.options["changeDays"])
        if wait is not None:
            await interaction.response.send_message(
                t(language, "gods.wait", when=f"<t:{int(wait.timestamp())}:R>"), ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content=t(language, "gods.chosen_private", god=god_name(
            language, key)), embed=None, view=None)
        await interaction.channel.send(t(language, "gods.chosen", user=interaction.user.mention,
                                         emoji=BY_KEY[key].emoji, god=god_name(language, key),
                                         power=power_text(language, key, self.options)),
                                       allowed_mentions=discord.AllowedMentions.none())


class GodsCommand:

    @app_commands.command(name="dieu", description="Deviens disciple d'un des Douze : chaque dieu donne un bonus dans les jeux.")
    @app_commands.guild_only()
    async def dieu(self, interaction: discord.Interaction) -> None:
        guild_id, language = interaction.guild_id, await self.bot.guild_settings.language(interaction.guild_id)
        options = await self.bot.guild_settings.options(guild_id, "krosmoz")
        mine = await follower_god(self.bot, guild_id, interaction.user.id)
        counts = await self.bot.database.god_counts(guild_id)

        embed = discord.Embed(title=t(language, "gods.title"), color=0xC9A227, description=(
            t(language, "gods.yours", emoji=mine.emoji, god=god_name(language, mine.key)) if mine
            else t(language, "gods.none")) + "\n" + t(language, "gods.change", days=options["changeDays"]))
        for god in GODS:
            embed.add_field(name=f"{god.emoji} {god_name(language, god.key)} · 👥 {counts.get(god.key, 0)}",
                            value=power_text(language, god.key, options))
        await interaction.response.send_message(embed=embed, ephemeral=True,
                                                view=GodPicker(self, interaction.user.id, language, options))
