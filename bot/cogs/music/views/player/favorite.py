import discord

from database.repositories.playlists.favorites import FAVORITES


class FavoriteButton:

    # =====================================================
    # FAVORIS DU SERVEUR
    # =====================================================

    @discord.ui.button(
        label="Favori",
        emoji="❤️",
        style=discord.ButtonStyle.secondary,
        custom_id="music:favorite",
    )
    async def favorite(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        # Ajoute le son en cours aux favoris (ou l'enlève s'il y est déjà) ; réponse visible par lui seul
        track = self.cog.get_state(self.guild_id).current

        if track is None or not track.webpage_url:
            await interaction.response.send_message("❌ Aucun son en cours à mettre en favori.", ephemeral=True)
            return

        owner = self.cog.bot.user.id if self.cog.bot.user else interaction.user.id
        added = await self.cog.bot.database.toggle_favorite(
            self.guild_id, owner, track.title, track.webpage_url, track.uploader, track.duration, track.thumbnail)

        text = (f"❤️ **{track.title}** ajouté aux **{FAVORITES}**. `/play favoris` pour les écouter."
                if added else f"💔 **{track.title}** retiré des **{FAVORITES}**.")
        await interaction.response.send_message(text, ephemeral=True)
