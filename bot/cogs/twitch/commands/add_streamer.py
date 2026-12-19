import discord

from discord import app_commands

from utils.checks import requires_permissions


class AddStreamerMixin:

    # =====================================================
    # /ADD-STREAMER
    # =====================================================

    @app_commands.command(name="add-streamer", description="Ajoute un streamer Twitch.")
    @app_commands.describe(
        user="Utilisateur Discord",
        twitch_username="Nom Twitch",
    )
    @requires_permissions(manage_guild=True)
    async def add_streamer(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        twitch_username: str,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        twitch_username = twitch_username.strip().lower()

        if not twitch_username:

            await interaction.followup.send(
                "❌ Le nom Twitch est vide.",
                ephemeral=True,
            )

            return

        try:

            exists = await self.twitch_service.user_exists(twitch_username)

        except Exception as error:

            print(f"❌ Twitch API : {error}")

            await interaction.followup.send(
                "❌ Impossible de vérifier " "le compte Twitch.",
                ephemeral=True,
            )

            return

        if not exists:

            await interaction.followup.send(
                f"❌ Le compte Twitch " f"**{twitch_username}** " f"n'existe pas.",
                ephemeral=True,
            )

            return

        success = await self.database.add_streamer(
            interaction.guild_id, user.id,
            twitch_username,
        )

        if not success:

            await interaction.followup.send(
                "❌ Impossible d'ajouter " "ce streamer.",
                ephemeral=True,
            )

            return

        await interaction.followup.send(
            f"✅ **{twitch_username}** " f"a été associé à {user.mention}.",
            ephemeral=True,
        )
