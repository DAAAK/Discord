import discord

from ..views.player import MusicPlayerView


class PlayerMessageMixin:

    async def update_player_message(
        self,
        guild: discord.Guild,
    ) -> None:

        state = self.get_state(guild.id)

        # Salon musique choisi : l'embed permanent y vit (voir home.py). Sinon : là où /play a été lancé.
        home = await self.home_channel(guild)
        channel = home

        if channel is None:
            if state.text_channel_id is None:
                return

            channel = guild.get_channel(state.text_channel_id)

        if not isinstance(
            channel,
            discord.TextChannel,
        ):
            return

        if state.player_message is not None and state.player_message.channel.id != channel.id:
            await self.delete_player_message(state)

        if state.player_message is None and home is not None:
            # Embed du salon musique pas encore retrouvé (ex. juste après un redémarrage) : pas de doublon
            found = await self.find_player_messages(home)
            state.player_message = found[0] if found else None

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
