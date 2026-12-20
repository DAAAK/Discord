"""Bouton « Claim » sous /gacha : le lanceur a quelques secondes de priorité, puis n'importe qui dans le salon
peut prendre le perso. Chaque membre a un délai entre deux claims (réglé sur le site, onglet Gacha)."""
import math
import time

import discord

from services.i18n import t

from .anilist import Character
from .draw import card_data
from .rarity import Rarity
from .roll import card_embed, xp_line

PRIORITY_SECONDS, CLAIM_SECONDS = 10, 60
NO_PING = discord.AllowedMentions.none()


class ClaimView(discord.ui.View):
    def __init__(self, cog, roller: discord.Member, character: Character, rarity: Rarity, rank: int,
                 next_roll: int | None, language: str):
        super().__init__(timeout=CLAIM_SECONDS)
        self.cog, self.roller, self.character, self.rarity, self.rank = cog, roller, character, rarity, rank
        self.next_roll, self.language = next_roll, language
        self.started, self.winner, self.message = time.monotonic(), None, None
        button = discord.ui.Button(label=t(language, "gacha.claim_button"), emoji="💖", style=discord.ButtonStyle.success)
        button.callback = self.claim
        self.add_item(button)

    def embed(self, lines: list[str]) -> discord.Embed:
        return card_embed(self.character, self.rarity, self.rank, self.language, lines, self.next_roll)

    async def _refuse(self, interaction: discord.Interaction, key: str, **values) -> None:
        await interaction.response.send_message(t(self.language, key, **values), ephemeral=True)

    async def claim(self, interaction: discord.Interaction) -> None:
        user, guild_id, database = interaction.user, interaction.guild_id, self.cog.bot.database
        priority = PRIORITY_SECONDS - (time.monotonic() - self.started)
        if self.winner is not None:
            return await self._refuse(interaction, "gacha.claim_taken")
        if user.id != self.roller.id and priority > 0:
            return await self._refuse(interaction, "gacha.claim_priority", user=self.roller.mention,
                                      seconds=math.ceil(priority))

        cooldown = (await self.cog.bot.guild_settings.options(guild_id, "gacha"))["claimCooldownMinutes"]
        if (next_at := await database.take_gacha_claim(guild_id, user.id, cooldown)) is not None:
            return await self._refuse(interaction, "gacha.claim_wait", when=f"<t:{int(next_at.timestamp())}:R>")
        card = card_data(self.character, self.rarity, self.rank)
        if self.winner is not None or not await database.claim_gacha_card(guild_id, user.id, card):
            await database.release_gacha_claim(guild_id, user.id)  # pris juste avant : son claim lui est rendu
            return await self._refuse(interaction, "gacha.claim_taken")

        self.winner = user
        self.stop()
        xp = await self.cog._reward(user, self.rarity, interaction.channel)
        lines = [t(self.language, "gacha.claimed", user=user.mention)] + xp_line(xp)
        await interaction.response.edit_message(embed=self.embed(lines), view=None)
        await interaction.followup.send(t(self.language, "gacha.claimed_announce", user=user.mention,
                                          name=self.character.name, rarity=self.rarity.emoji), allowed_mentions=NO_PING)

    async def on_timeout(self) -> None:
        if self.message is not None and self.winner is None:
            try:
                await self.message.edit(embed=self.embed([t(self.language, "gacha.claim_expired")]), view=None)
            except discord.HTTPException:
                pass
