import discord

from discord import app_commands

from utils.checks import requires_permissions


class UpdateStreamerMixin:

    # =====================================================
    # /UPDATE-STREAMER
    # =====================================================

    @app_commands.command(
        name="update-streamer",
        description="Modifie le streamer Twitch d'un utilisateur.",
    )
    @app_commands.describe(
        user="Utilisateur Discord",
        new_username="Nouveau nom Twitch",
    )
    @requires_permissions(manage_guild=True)
    async def update_streamer(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        new_username: str,
    ) -> None:

        await interaction.response.defer(ephemeral=True)

        new_username = new_username.strip().lower()

        if not new_username:

            await interaction.followup.send(
                "❌ Le nom Twitch est vide.",
                ephemeral=True,
            )
            return

        try:

            exists = await self.twitch_service.user_exists(new_username)

        except Exception as error:

            print(f"❌ Twitch API : {error}")

            await interaction.followup.send(
                "❌ Impossible de vérifier " "le compte Twitch.",
                ephemeral=True,
            )

            return

        if not exists:

            await interaction.followup.send(
                f"❌ Le compte Twitch " f"**{new_username}** n'existe pas.",
                ephemeral=True,
            )

            return

        success = await self.database.update_streamer(
            interaction.guild_id, user.id,
            new_username,
        )

        if not success:

            await interaction.followup.send(
                f"❌ Aucun streamer Twitch " f"n'est associé à {user.mention}.",
                ephemeral=True,
            )

            return

        # Important :
        # on remet le statut à offline afin que le watcher
        # puisse détecter le nouveau compte correctement.
        await self.database.update_live_status(
            interaction.guild_id, user.id,
            False,
        )

        await interaction.followup.send(
            f"✅ Le compte Twitch de "
            f"{user.mention} est maintenant "
            f"**{new_username}**.",
            ephemeral=True,
        )
