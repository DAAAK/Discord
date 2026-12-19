from pathlib import Path

import discord
from discord import app_commands

from services.i18n import t


class ProfileCommandMixin:
    
    # =====================================================
    # /PROFILE
    # =====================================================

    @app_commands.command(
        name="profile", description="Affiche un avis de recherche western avec la prime d'un membre."
    )
    @app_commands.describe(user="Le membre recherché (toi par défaut)")
    async def profile(
        self, interaction: discord.Interaction, user: discord.Member | None = None
    ) -> None:

        await interaction.response.defer()

        language = await self.bot.guild_settings.language(interaction.guild_id)

        if interaction.guild is None:
            await interaction.followup.send(t(language, "common.guild_only"), ephemeral=True)
            return

        target = interaction.guild.get_member((user or interaction.user).id)

        if target is None:
            await interaction.followup.send(t(language, "rank.member_not_found"), ephemeral=True)
            return

        guild_id = interaction.guild_id
        image_path: Path | None = None

        try:
            image_path = await self.image_service.generate_profile_card(
                user=target,
                display_name=target.display_name,
                guild_id=guild_id,
                xp=await self.database.get_user_xp(guild_id, target.id),
                level=await self.database.get_user_level(guild_id, target.id),
                rank=await self.database.get_user_rank(guild_id, target.id),
                joined_at=target.joined_at,
                language=language,
            )

            await interaction.followup.send(file=discord.File(image_path, filename="profile.png"))

        except Exception as error:

            print(f"❌ Erreur /profile : {error}")

            await interaction.followup.send(t(language, "profile.error"), ephemeral=True)

        finally:

            if image_path is not None and image_path.exists():
                image_path.unlink()
