from pathlib import Path

import discord
from discord import app_commands


class RankCommandMixin:

    # =====================================================
    # /RANK
    # =====================================================

    @app_commands.command(
        name="rank", description="Affiche le rang et l'XP d'un utilisateur."
    )
    @app_commands.describe(user="L'utilisateur dont tu veux voir le rang")
    async def rank(
        self, interaction: discord.Interaction, user: discord.Member | None = None
    ) -> None:

        await interaction.response.defer()

        selected_user = user or interaction.user

        if interaction.guild is None:
            await interaction.followup.send(
                "Cette commande doit être utilisée dans un serveur.", ephemeral=True
            )
            return

        target = interaction.guild.get_member(selected_user.id)

        if target is None:
            await interaction.followup.send(
                "Impossible de récupérer ce membre.", ephemeral=True
            )
            return

        print(f"STATUS DEBUG | " f"{target.display_name} = {target.status}")

        xp = await self.database.get_user_xp(interaction.guild_id, target.id)

        level = await self.database.get_user_level(interaction.guild_id, target.id)

        rank = await self.database.get_user_rank(interaction.guild_id, target.id)

        _, current_xp, next_level_xp, _ = self.database.get_xp_stats(xp, level)

        image_path: Path | None = None

        try:
            print(f"STATUS DEBUG | " f"{target.display_name} = {target.status}")
            image_path = await self.image_service.generate_rank_card(
                user=target,
                display_name=target.display_name,
                status=target.status,
                level=level,
                rank=rank,
                current_xp=current_xp,
                next_level_xp=next_level_xp,
            )

            await interaction.followup.send(
                file=discord.File(image_path, filename="rank.png")
            )

        except Exception as error:

            print(f"❌ Erreur /rank : {error}")

            await interaction.followup.send(
                "Une erreur est survenue pendant " "la génération de la carte de rang.",
                ephemeral=True,
            )

        finally:

            if image_path is not None and image_path.exists():
                image_path.unlink()
