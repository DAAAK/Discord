import discord


async def audit(interaction: discord.Interaction, action: str, **details) -> None:
    """Note une modification faite depuis Discord (visible dans l'historique du site)."""
    if interaction.guild_id is None:
        return

    try:
        await interaction.client.database.add_audit_entry(
            interaction.guild_id, interaction.user.id, str(interaction.user), action, details
        )
    except Exception as error:  # l'historique ne doit jamais faire échouer une commande
        print(f"⚠️ Historique non enregistré ({action}): {error}")
