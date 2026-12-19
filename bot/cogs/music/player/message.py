import discord

from ..views.player import MusicPlayerView


class PlayerMessageMixin:

    async def update_player_message(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        if state.text_channel_id is None:
            return

        channel = guild.get_channel(state.text_channel_id)

        if not isinstance(
            channel,
            discord.TextChannel,
        ):
            return

        embed = self.create_player_embed(state)

        view = MusicPlayerView(
            self,
            guild.id,
        )

        # ==========================================
        # Modifier le player existant
        # ==========================================

        if state.player_message:

            try:

                await state.player_message.edit(
                    embed=embed,
                    view=view,
                )

                return

            except discord.NotFound:

                state.player_message = None

            except discord.HTTPException as error:

                print(f"❌ Update player : {error}")

        # ==========================================
        # Sinon créer le player
        # ==========================================

        try:

            state.player_message = await channel.send(
                embed=embed,
                view=view,
            )

        except discord.HTTPException as error:

            print(f"❌ Création player : {error}")
