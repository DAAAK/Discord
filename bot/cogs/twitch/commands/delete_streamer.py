import discord

from discord import app_commands

from utils.checks import requires_permissions


class DeleteStreamerMixin:

    # =====================================================
    # /DELETE-STREAMER
    # =====================================================

    @app_commands.command(
        name="delete-streamer", description="Supprime un streamer Twitch."
    )
    @app_commands.describe(user="Utilisateur Discord à supprimer")
    @requires_permissions(manage_guild=True)
    async def delete_streamer(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        success = await self.database.delete_streamer(interaction.guild_id, user.id)

        if not success:

            await interaction.followup.send(
                f"❌ Aucun streamer Twitch " f"n'est associé à {user.mention}.",
                ephemeral=True,
            )

            return

        await interaction.followup.send(
            f"🗑️ Le streamer Twitch associé à " f"{user.mention} a été supprimé.",
            ephemeral=True,
        )
