"""Bouton « Claim » sous /gacha : le premier qui clique dans le salon prend le perso (le site peut donner
quelques secondes de priorité au lanceur, 0 par défaut). Chaque membre a un délai entre deux claims (réglé sur le site, onglet Gacha).

Le bouton n'expire jamais : tout ce qu'il faut (perso, rareté, lanceur, heure du tirage) est dans son
custom_id, et le reste de la carte (nom, anime, image) est relu dans l'embed du message. Il marche donc
encore après un redémarrage du bot, jusqu'à ce que quelqu'un prenne le perso."""
import math
import re
import time

import discord

from services.gods import god_bonus
from services.i18n import t

from .anilist import Character
from .draw import card_data
from .rarity import BY_KEY, Rarity
from .roll import xp_line
LINES_FIELD = 2  # champs de la carte : rareté, popularité, lignes (claim, XP…), tirages restants
CUSTOM_ID = "gacha:claim:{character}:{rarity}:{rank}:{roller}:{started}"
NO_PING = discord.AllowedMentions.none()


def character_from_embed(embed: discord.Embed, character_id: int, rarity: Rarity, language: str) -> Character:
    """Le perso affiché sur la carte (voir roll.card_embed), sans redemander à AniList."""
    name = (embed.title or "").removeprefix(f"{rarity.emoji} ")
    anime = (embed.description or "").strip("*")
    if anime == t(language, "gacha.unknown_anime"):
        anime = None
    return Character(character_id, name, anime or None, embed.image.url if embed.image else None, embed.url)


async def claim_priority(bot, guild_id: int) -> int:
    """Secondes pendant lesquelles seul le lanceur peut claim (réglage du site, onglet Gacha ; 0 = personne)."""
    return (await bot.guild_settings.options(guild_id, "gacha"))["claimPrioritySeconds"]


async def claim_cooldown(bot, guild_id: int, user_id: int) -> int:
    """Minutes entre deux claims pour ce membre (réglage du site, moins le bonus d'Osamodas avec /dieu)."""
    cooldown = (await bot.guild_settings.options(guild_id, "gacha"))["claimCooldownMinutes"]
    return cooldown - cooldown * await god_bonus(bot, guild_id, user_id, "claim") // 100


class ClaimButton(discord.ui.DynamicItem[discord.ui.Button],
                  template=r"gacha:claim:(?P<character>\d+):(?P<rarity>[a-z]+):(?P<rank>\d+):(?P<roller>\d+):(?P<started>\d+)"):

    def __init__(self, character_id: int, rarity: Rarity, rank: int, roller_id: int, started: int,
                 label: str = "Claim"):
        super().__init__(discord.ui.Button(
            label=label, emoji="🎴", style=discord.ButtonStyle.success,
            custom_id=CUSTOM_ID.format(character=character_id, rarity=rarity.key, rank=rank, roller=roller_id,
                                       started=started),
        ))
        self.character_id, self.rarity, self.rank = character_id, rarity, rank
        self.roller_id, self.started = roller_id, started

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match: re.Match[str], /):
        return cls(int(match["character"]), BY_KEY[match["rarity"]], int(match["rank"]), int(match["roller"]),
                   int(match["started"]), item.label or "Claim")

    @staticmethod
    def view(character_id: int, rarity: Rarity, rank: int, roller_id: int, language: str) -> discord.ui.View:
        view = discord.ui.View(timeout=None)
        view.add_item(ClaimButton(character_id, rarity, rank, roller_id, int(time.time()),
                                  t(language, "gacha.claim_button")))
        return view

    async def callback(self, interaction: discord.Interaction) -> None:
        client, user, guild_id = interaction.client, interaction.user, interaction.guild_id
        database, language = client.database, await client.guild_settings.language(guild_id)

        async def refuse(key: str, **values) -> None:
            await interaction.followup.send(t(language, key, **values), ephemeral=True)
        priority = await claim_priority(client, guild_id) - (time.time() - self.started)
        if user.id != self.roller_id and priority > 0:
            text = t(language, "gacha.claim_priority", user=f"<@{self.roller_id}>", seconds=math.ceil(priority))
            return await interaction.response.send_message(text, ephemeral=True)
        await interaction.response.defer()  # Discord coupe au bout de 3 s : la base et l'XP passent après
        cooldown = await claim_cooldown(client, guild_id, user.id)
        if (next_at := await database.take_gacha_claim(guild_id, user.id, cooldown)) is not None:
            return await refuse("gacha.claim_wait", when=f"<t:{int(next_at.timestamp())}:R>")
        embed = interaction.message.embeds[0].copy()
        character = character_from_embed(embed, self.character_id, self.rarity, language)
        if not await database.claim_gacha_card(guild_id, user.id, card_data(character, self.rarity, self.rank)):
            await database.release_gacha_claim(guild_id, user.id)  # pris juste avant : son claim lui est rendu
            await refuse("gacha.claim_taken")
            try:  # pris ailleurs (même perso tiré deux fois) : le bouton n'a plus lieu d'être
                await interaction.message.edit(view=None)
            except discord.HTTPException:
                pass
            return

        xp = await client.get_cog("GachaCog")._reward(user, self.rarity, interaction.channel)
        lines = [t(language, "gacha.claimed", user=user.mention)] + xp_line(xp)
        embed.set_field_at(LINES_FIELD, name="\u200b", value="\n".join(lines), inline=False)
        await interaction.edit_original_response(embed=embed, view=None)
        await interaction.followup.send(t(language, "gacha.claimed_announce", user=user.mention,
                                          name=character.name, rarity=self.rarity.emoji), allowed_mentions=NO_PING)
