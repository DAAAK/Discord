import discord
from discord import app_commands

from services.i18n import t

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


class LeaderboardCommandMixin:

    @app_commands.command(name="leaderboard", description="Affiche le classement XP du serveur.")
    async def leaderboard(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        guild = interaction.guild
        language = await self.bot.guild_settings.language(interaction.guild_id)

        if guild is None:
            await interaction.followup.send(t(language, "common.guild_only"), ephemeral=True)
            return

        # Top 10 des membres encore présents sur le serveur (sans les bots)
        entries = []
        for user_id, _, level, xp in await self.database.get_leaderboard(guild.id):
            member = guild.get_member(user_id)
            if member is not None and not member.bot:
                entries.append((member, level, xp))
            if len(entries) >= 10:
                break

        if not entries:
            await interaction.followup.send(t(language, "leaderboard.empty"))
            return

        path = None
        try:
            path = await self.image_service.generate_leaderboard_card(guild, entries, language)
            await interaction.followup.send(file=discord.File(path, filename="classement.png"))
        except Exception as error:  # image ratée : on affiche quand même le classement
            print(f"❌ Image du classement ratée sur {guild.name}: {error}")
            await interaction.followup.send(embed=self._leaderboard_embed(guild, entries, language))
        finally:
            if path is not None:
                path.unlink(missing_ok=True)

    @staticmethod
    def _leaderboard_embed(guild: discord.Guild, entries, language: str) -> discord.Embed:
        lines = [
            f"{MEDALS.get(position, f'`#{position}`')} **{member.display_name}**\n"
            + t(language, "leaderboard.line", level=level, xp=f"{xp:,}")
            for position, (member, level, xp) in enumerate(entries, start=1)
        ]
        embed = discord.Embed(title="🏆 Leaderboard", description="\n\n".join(lines), color=discord.Color.gold())
        embed.set_footer(text=f"{guild.name} • Top 10")
        return embed
