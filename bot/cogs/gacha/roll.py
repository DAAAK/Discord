import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .anilist import Character
from .paid import SkipCooldownView
from .rarity import Rarity, roll_rarity
from .trio import safe_check_trios


def card_embed(character: Character, rarity: Rarity, rank: int, language: str, lines: list[str] | tuple = (),
               next_roll: int | None = None) -> discord.Embed:
    """Carte d'un perso tiré : rareté, popularité, puis `lines` (claim, propriétaire, XP…)."""
    embed = discord.Embed(
        title=f"{rarity.emoji} {character.name}",
        url=character.url,
        description=f"*{character.anime or t(language, 'gacha.unknown_anime')}*",
        color=rarity.color,
    )
    embed.add_field(name=t(language, "gacha.rarity"), value=f"{rarity.star_text}\n**{rarity.name(language)}**")
    embed.add_field(name=t(language, "gacha.popularity"), value=t(language, "gacha.rank", rank=f"{rank:,}".replace(",", " ")))
    if lines:
        embed.add_field(name="\u200b", value="\n".join(lines), inline=False)
    if next_roll is not None:  # seulement après un /gacha
        embed.add_field(name="\u200b", value=t(language, "gacha.next", when=f"<t:{next_roll}:R>"), inline=False)
    if character.image:
        embed.set_image(url=character.image)
    return embed


def xp_line(xp: int) -> list[str]:
    return [f"✨ +{xp} XP"] if xp else []


class GachaRollCommand:

    @app_commands.command(name="gacha", description="Tire un perso d'anime au hasard (une fois par heure) : claim-le avant les autres !")
    @channel_only("gacha")
    async def gacha(self, interaction: discord.Interaction) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        cooldown = (await self.bot.guild_settings.options(guild_id, "gacha"))["cooldownMinutes"]

        next_at = await self.bot.database.claim_gacha_roll(guild_id, member.id, cooldown)

        if next_at is not None and await self._free_roll(interaction, language):
            return
        if next_at is not None:  # trop tôt : bouton pour tirer quand même en payant (module Économie)
            when = f"<t:{int(next_at.timestamp())}:R>"
            view = await SkipCooldownView.create(self, member, cooldown)
            await interaction.response.send_message(t(language, "gacha.cooldown", when=when), ephemeral=True,
                                                    **({"view": view} if view else {}))
            return

        await interaction.response.defer()
        if not await self.roll_for_claim(interaction, roll_rarity(), cooldown):
            await self.bot.database.release_gacha_roll(guild_id, member.id)

    async def _free_roll(self, interaction: discord.Interaction, language: str) -> bool:
        """Délai pas fini mais un lancer gratuit (gagné à la roue) en réserve : il est utilisé, sans toucher
        au délai. False si le membre n'en a pas."""
        guild_id, member = interaction.guild_id, interaction.user
        left = await self.bot.database.use_gacha_ticket(guild_id, member.id)
        if left is None:
            return False
        await interaction.response.defer()
        if await self.roll_for_claim(interaction, roll_rarity(), None):
            await interaction.followup.send(t(language, "gacha.ticket_used", count=left), ephemeral=True)
        else:  # AniList en panne : le lancer est rendu
            await self.bot.database.add_gacha_tickets(guild_id, member.id, 1)
        return True

    async def _reward(self, member: discord.Member, rarity, channel) -> int:
        """XP du perso tiré : réglée par rareté sur le site (onglet Gacha), sinon celle de shared/gacha.json."""
        options = await self.bot.guild_settings.options(member.guild.id, "gacha")
        xp = await give_xp(self.bot, member, options.get(f"xp{rarity.key.capitalize()}", rarity.xp), channel)
        await safe_check_trios(self.bot, member, channel)  # un nouveau perso peut compléter un trio
        return xp


async def give_xp(bot, member: discord.Member, xp: int, channel) -> int:
    """XP gagnée (gacha, quiz), si le module XP est activé sur le serveur (sinon 0)."""
    if not await bot.guild_settings.is_enabled(member.guild.id, "xp"):
        return 0

    leveled_up, level, total = await bot.database.add_xp(member.guild.id, member.id, member.display_name, xp)

    if leveled_up:
        await bot.xp_service.send_level_up(member, level, total, channel)

    return xp
