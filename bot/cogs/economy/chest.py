"""Coffre sauvage : de temps en temps, un coffre apparaît dans un salon choisi sur le site (seulement s'il
y a eu des messages récemment). Le premier qui clique gagne des pièces, et parfois un objet."""
import random
import time

import discord
from discord.ext import commands, tasks

from services.economy import economy_options
from services.i18n import t

from .prizes import chest_coins, chest_item, give_coins, give_item

ACTIVE_SECONDS = 30 * 60  # un coffre n'apparaît que dans un salon où quelqu'un a parlé il y a moins de 30 min
CHEST_SECONDS = 10 * 60  # ensuite, il disparaît
MIN_MINUTES = 5  # pas plus d'un coffre toutes les 5 min environ, même si le site dit moins


class ChestView(discord.ui.View):
    def __init__(self, bot, options: dict, language: str):
        super().__init__(timeout=CHEST_SECONDS)
        self.bot, self.options, self.language = bot, options, language
        self.message: discord.Message | None = None
        self.opened = False
        button = discord.ui.Button(label=t(language, "economy.chest_open"), emoji="🗝️", style=discord.ButtonStyle.success)
        button.callback = self.open
        self.add_item(button)

    async def open(self, interaction: discord.Interaction) -> None:
        if self.opened:  # deux clics en même temps : seul le premier compte
            await interaction.response.send_message(t(self.language, "economy.chest_late"), ephemeral=True)
            return
        self.opened = True
        self.stop()
        await interaction.response.defer()
        member, options, language = interaction.user, self.options, self.language
        found = [await give_coins(self.bot, member, chest_coins(options), options, language)]
        item = chest_item(options)
        if item and (line := await give_item(self.bot, interaction, member, item, language)):
            found.append(line)
        await self.bot.database.log_reward(member.guild.id, member.id, "chest", " + ".join(found))
        text = t(language, "economy.chest_opened", user=member.mention, prize="\n".join(found))
        await interaction.edit_original_response(embed=discord.Embed(description=text, color=0x2ECC71), view=None)

    async def on_timeout(self) -> None:
        if self.message is not None and not self.opened:
            try:
                await self.message.edit(embed=discord.Embed(description=t(self.language, "economy.chest_gone"),
                                                            color=0x95A5A6), view=None)
            except discord.HTTPException:
                pass


class WildChests:
    """Fait apparaître les coffres : en moyenne toutes les `chestEveryMinutes` minutes par serveur (0 : jamais)."""

    @commands.Cog.listener("on_message")
    async def _note_activity(self, message: discord.Message) -> None:
        if message.guild is not None and not message.author.bot:
            self.chat_activity[message.channel.id] = (message.guild.id, time.monotonic())

    @tasks.loop(minutes=1)
    async def spawn_chests(self) -> None:
        now = time.monotonic()
        active: dict[int, list[int]] = {}
        for channel_id, (guild_id, seen) in list(self.chat_activity.items()):
            if now - seen > ACTIVE_SECONDS:
                del self.chat_activity[channel_id]
            else:
                active.setdefault(guild_id, []).append(channel_id)
        for guild_id, channels in active.items():
            try:
                await self._maybe_spawn(guild_id, channels, now)
            except Exception as error:  # un serveur en erreur n'empêche pas les autres
                print(f"⚠️ Coffre sauvage impossible sur {guild_id} ({error})")

    async def _maybe_spawn(self, guild_id: int, channels: list[int], now: float) -> None:
        options = await economy_options(self.bot, guild_id)
        allowed = [c for c in channels if str(c) in options.get("chestChannels", [])] if options else []
        minutes = options["chestEveryMinutes"] if options else 0
        every = max(minutes, MIN_MINUTES) * 60 if minutes else 0
        if not allowed or every <= 0:
            return
        due = self.next_chest.setdefault(guild_id, now + every * random.uniform(0.5, 1.5))
        if now < due:
            return
        self.next_chest[guild_id] = now + every * random.uniform(0.5, 1.5)
        channel = self.bot.get_channel(random.choice(allowed))
        if channel is None:
            return
        language = await self.bot.guild_settings.language(guild_id)
        view = ChestView(self.bot, options, language)
        embed = discord.Embed(title=t(language, "economy.chest_title"), description=t(language, "economy.chest_text"),
                              color=0xF1C40F)
        view.message = await channel.send(embed=embed, view=view)

    @spawn_chests.before_loop
    async def _chests_wait_until_ready(self) -> None:
        await self.bot.wait_until_ready()
