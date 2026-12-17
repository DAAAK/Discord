import discord

from discord import app_commands


class PlaylistAutocomplete:

    # =========================================================
    # PLAYLIST AUTOCOMPLETE
    # =========================================================

    async def playlist_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:

        if interaction.guild is None:
            return []

        playlists = await self.db.get_user_playlists(
            interaction.guild.id,
            interaction.user.id,
        )

        current = current.lower()

        choices = []

        for playlist in playlists:

            name = playlist["name"]

            if current in name.lower():
                choices.append(
                    app_commands.Choice(
                        name=name,
                        value=name,
                    )
                )

        return choices[:25]

    async def guild_playlist_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:

        if interaction.guild is None:
            return []

        playlists = await self.db.get_guild_playlists(
            interaction.guild.id,
        )

        current_lower = current.lower()

        return [
            app_commands.Choice(
                name=row["name"],
                value=row["name"],
            )
            for row in playlists
            if current_lower in row["name"].lower()
        ][:25]


playlist_autocomplete = PlaylistAutocomplete.playlist_autocomplete
guild_playlist_autocomplete = PlaylistAutocomplete.guild_playlist_autocomplete
