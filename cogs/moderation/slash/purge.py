import discord
from discord import app_commands

from utils.checks import has_required_role


class PurgeCommandMixin:

    # =====================================================
    # /PURGE
    # =====================================================

    @app_commands.command(
        name="purge", description="Supprime plusieurs messages du salon."
    )
    @app_commands.describe(amount="Nombre de messages à supprimer")
    @has_required_role()
    async def purge(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100]
    ) -> None:

        channel = interaction.channel

        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                "❌ Cette commande doit être utilisée " "dans un salon textuel.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        try:
            deleted = await channel.purge(limit=amount)

        except discord.Forbidden:
            await interaction.followup.send(
                "❌ Je n'ai pas la permission " "de supprimer les messages.",
                ephemeral=True,
            )
            return

        except discord.HTTPException as error:
            print(f"❌ Erreur /purge : {error}")

            await interaction.followup.send(
                "❌ Une erreur est survenue pendant " "la suppression.", ephemeral=True
            )
            return

        await interaction.followup.send(
            f"🧹 **{len(deleted)}** message(s) supprimé(s).", ephemeral=True
        )
