import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .anilist import AniListUnavailable, Character, character_at
from .rarity import Rarity, roll_rank, roll_rarity


def card_embed(character: Character, rarity: Rarity, rank: int, copies: int, xp: int, next_roll: int | None,
               language: str) -> discord.Embed:
    embed = discord.Embed(
        title=f"{rarity.emoji} {character.name}",
        url=character.url,
        description=f"*{character.anime or t(language, 'gacha.unknown_anime')}*",
        color=rarity.color,
    )
    embed.add_field(name=t(language, "gacha.rarity"), value=f"{rarity.star_text}\n**{rarity.name(language)}**")
    embed.add_field(name=t(language, "gacha.popularity"), value=t(language, "gacha.rank", rank=f"{rank:,}".replace(",", " ")))
    embed.add_field(name="XP", value=f"+{xp}" if xp else "—")
    embed.add_field(
        name="\u200b",
        value=t(language, "gacha.duplicate", copies=copies) if copies > 1 else t(language, "gacha.new"),
        inline=False,
    )
    if next_roll is not None:  # pas pour une fusion : elle ne compte pas comme un tirage
        embed.add_field(name="\u200b", value=t(language, "gacha.next", when=f"<t:{next_roll}:R>"), inline=False)

    if character.image:
        embed.set_image(url=character.image)

    return embed


class GachaRollCommand:

    @app_commands.command(name="gacha", description="Tire un perso d'anime au hasard (une fois par heure).")
    @channel_only("gacha")
    async def gacha(self, interaction: discord.Interaction) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        cooldown = (await self.bot.guild_settings.options(guild_id, "gacha"))["cooldownMinutes"]

        next_at = await self.bot.database.claim_gacha_roll(guild_id, member.id, cooldown)

        if next_at is not None:
            when = f"<t:{int(next_at.timestamp())}:R>"
            await interaction.response.send_message(t(language, "gacha.cooldown", when=when), ephemeral=True)
            return

        await interaction.response.defer()
        rarity = roll_rarity()
        rank = roll_rank(rarity)

        try:
            character = await character_at(rank)
        except AniListUnavailable as error:
            print(f"⚠️ Gacha : AniList indisponible ({error})")
            await self.bot.database.release_gacha_roll(guild_id, member.id)
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return

        copies = await self.bot.database.add_gacha_card(guild_id, member.id, {
            "id": character.id, "name": character.name, "anime": character.anime, "image": character.image,
            "rarity": rarity.key, "rank": rank,
        })
        xp = await self._reward(member, rarity.xp, interaction.channel)
        next_roll = int(discord.utils.utcnow().timestamp()) + cooldown * 60

        await interaction.followup.send(embed=card_embed(character, rarity, rank, copies, xp, next_roll, language))

    async def _reward(self, member: discord.Member, xp: int, channel) -> int:
        return await give_xp(self.bot, member, xp, channel)


async def give_xp(bot, member: discord.Member, xp: int, channel) -> int:
    """XP gagnée (gacha, quiz), si le module XP est activé sur le serveur (sinon 0)."""
    if not await bot.guild_settings.is_enabled(member.guild.id, "xp"):
        return 0

    leveled_up, level, total = await bot.database.add_xp(member.guild.id, member.id, member.display_name, xp)

    if leveled_up:
        await bot.xp_service.send_level_up(member, level, total, channel)

    return xp
