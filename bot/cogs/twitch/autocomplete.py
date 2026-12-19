import discord

from discord import app_commands


class TwitchAutocompleteMixin:

    # =====================================================
    # AUTOCOMPLETE
    # =====================================================

    async def streamer_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:

        streamers = await self.database.get_guild_streamers(interaction.guild_id)

        choices = []

        for _, twitch_username, _ in streamers:

            if current.lower() not in twitch_username.lower():
                continue

            choices.append(
                app_commands.Choice(
                    name=twitch_username,
                    value=twitch_username,
                )
            )

            if len(choices) >= 25:
                break

        return choices
