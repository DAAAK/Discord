"""Lecteur permanent : un seul embed musique, toujours présent dans le salon choisi pour la musique
(/setup ou le site), mis à jour par les commandes et les boutons. « Aucune musique en cours » quand
rien ne joue, au lieu de disparaître.

Pas besoin de base de données : au démarrage, on retrouve l'embed dans les derniers messages du salon
(un message du bot avec des boutons « music: ») et on y rebranche les boutons.
Sans salon musique choisi, rien ne change : le lecteur s'affiche là où /play a été lancé.
"""
import discord
from discord.ext import commands

HISTORY_LIMIT = 50  # messages relus pour retrouver l'embed après un redémarrage


def is_player_message(message: discord.Message, bot_id: int) -> bool:
    if message.author.id != bot_id:
        return False
    return any(getattr(child, "custom_id", "") and child.custom_id.startswith("music:")
               for row in message.components for child in getattr(row, "children", []))


class PlayerHomeMixin:

    async def home_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        """Le salon musique choisi pour ce serveur, si la musique y est activée."""
        settings = self.bot.guild_settings
        if not await settings.is_enabled(guild.id, "music"):
            return None
        channel = guild.get_channel(await settings.channel_for(guild.id, "music") or 0)
        return channel if isinstance(channel, discord.TextChannel) else None

    async def find_player_messages(self, channel: discord.TextChannel) -> list[discord.Message]:
        try:
            return [message async for message in channel.history(limit=HISTORY_LIMIT)
                    if is_player_message(message, self.bot.user.id)]
        except discord.HTTPException:  # pas le droit de lire l'historique : on en reposera un
            return []

    async def setup_player_home(self, guild: discord.Guild) -> None:
        """Remet l'embed dans le salon musique : le retrouve (et supprime les doublons) ou le crée."""
        channel = await self.home_channel(guild)
        if channel is None:
            return

        state = self.get_state(guild.id)
        if state.player_message is None:
            found = await self.find_player_messages(channel)  # du plus récent au plus ancien
            state.player_message = found[0] if found else None
            for duplicate in found[1:]:
                try:
                    await duplicate.delete()
                except discord.HTTPException:
                    pass

        state.text_channel_id = channel.id
        # Crée l'embed ou le met à jour (et le déplace si le salon musique a changé). Éditer l'embed
        # retrouvé y rebranche aussi les boutons après un redémarrage.
        await self.update_player_message(guild)

    async def delete_player_message(self, state) -> None:
        if state.player_message is None:
            return
        try:
            await state.player_message.delete()
        except discord.NotFound:
            pass
        except discord.HTTPException as error:
            print(f"❌ Suppression player : {error}")
        state.player_message = None

    async def close_player(self, guild: discord.Guild) -> None:
        """Après /leave ou le bouton Quitter (état déjà vidé) : l'embed du salon musique reste, en
        « Aucune musique en cours » ; sans salon musique, il est supprimé comme avant."""
        state = self.get_state(guild.id)
        if await self.home_channel(guild) is not None:
            await self.setup_player_home(guild)
            return
        await self.delete_player_message(state)
        state.text_channel_id = None

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            try:
                await self.setup_player_home(guild)
            except Exception as error:
                print(f"❌ Lecteur musique de {guild.name} : {error}")

    @commands.Cog.listener()
    async def on_guild_configured(self, guild: discord.Guild) -> None:
        # Salon musique choisi ou changé (/setup ou site) : l'embed s'y installe
        await self.setup_player_home(guild)
