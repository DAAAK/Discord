import random

import discord


class ShuffleButton:

    @discord.ui.button(
        label="Random",
        emoji="🔀",
        style=discord.ButtonStyle.secondary,
        custom_id="music:shuffle",
    )
    async def shuffle(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ) -> None:

        state = self.cog.get_state(self.guild_id)

        if not state.playlist_mode:

            await interaction.response.send_message(
                "❌ Le mode aléatoire est disponible " "uniquement pour les playlists.",
                ephemeral=True,
            )
            return

        if len(state.queue) < 2:

            await interaction.response.send_message(
                "❌ Il n'y a pas assez de morceaux " "dans la file d'attente.",
                ephemeral=True,
            )
            return

        # Active / désactive
        state.shuffle_enabled = not state.shuffle_enabled

        if state.shuffle_enabled:
            random.shuffle(state.queue)

        await interaction.response.defer()

        await self.cog.update_player_message(interaction.guild)
