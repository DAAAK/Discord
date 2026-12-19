import discord
from discord import app_commands


class LeaderboardCommandMixin:

    @app_commands.command(
        name="leaderboard", description="Affiche le classement XP du serveur."
    )
    async def leaderboard(self, interaction: discord.Interaction) -> None:

        await interaction.response.defer()

        leaderboard = await self.database.get_leaderboard(interaction.guild_id)

        if not leaderboard:
            await interaction.followup.send("Le classement XP est vide.")
            return

        if interaction.guild is None:
            await interaction.followup.send(
                "Cette commande doit être utilisée " "dans un serveur.", ephemeral=True
            )
            return

        lines = []

        position = 0

        for user_id, username, level, xp in leaderboard:

            # On évite d'afficher les utilisateurs
            # qui ne sont plus sur le serveur.
            member = interaction.guild.get_member(user_id)

            if member is None:
                continue

            if member.bot:
                continue

            position += 1

            if position == 1:
                medal = "🥇"
            elif position == 2:
                medal = "🥈"
            elif position == 3:
                medal = "🥉"
            else:
                medal = f"`#{position}`"

            lines.append(
                f"{medal} **{member.display_name}**\n"
                f"└ Niveau **{level}** • "
                f"{xp:,} XP"
            )

            if position >= 10:
                break

        if not lines:
            await interaction.followup.send("Aucun utilisateur à afficher.")
            return

        embed = discord.Embed(
            title="🏆 Leaderboard",
            description="\n\n".join(lines),
            color=discord.Color.gold(),
        )

        if interaction.guild.icon:
            embed.set_thumbnail(url=interaction.guild.icon.url)

        embed.set_footer(text=f"{interaction.guild.name} • Top 10")

        await interaction.followup.send(embed=embed)
