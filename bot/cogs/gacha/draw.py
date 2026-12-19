"""Tirer des persos et les afficher : /gacha, tirages payés, articles de la boutique (aussi offerts)."""
import discord

from services.i18n import t

from .anilist import AniListUnavailable, character_at
from .rarity import RARITIES, Rarity, roll_rank, roll_rarity
from .roll import card_embed


class GachaDrawMixin:

    async def _draw_one(self, member: discord.Member, rarity: Rarity, channel):
        """(perso, rang, exemplaires, XP) ajouté à la collection ; None si AniList ne répond pas."""
        rank = roll_rank(rarity)
        try:
            character = await character_at(rank)
        except AniListUnavailable as error:
            print(f"⚠️ Gacha : AniList indisponible ({error})")
            return None
        copies = await self.bot.database.add_gacha_card(member.guild.id, member.id, {
            "id": character.id, "name": character.name, "anime": character.anime, "image": character.image,
            "rarity": rarity.key, "rank": rank,
        })
        return character, rank, copies, await self._reward(member, rarity.xp, channel)

    async def draw(self, interaction: discord.Interaction, rarity: Rarity, cooldown: int | None,
                   member: discord.Member | None = None) -> bool:
        """Tire un perso de cette rareté pour `member` (par défaut : celui qui a cliqué) et l'affiche
        (réponse déjà différée). False si AniList ne répond pas (le membre est prévenu)."""
        member = member or interaction.user
        language = await self.bot.guild_settings.language(member.guild.id)
        drawn = await self._draw_one(member, rarity, interaction.channel)

        if drawn is None:
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return False

        character, rank, copies, xp = drawn
        next_roll = int(discord.utils.utcnow().timestamp()) + cooldown * 60 if cooldown else None
        embed = card_embed(character, rarity, rank, copies, xp, next_roll, language)
        if member.id != interaction.user.id:
            embed.set_author(name=member.display_name, icon_url=member.display_avatar.url)
        await interaction.followup.send(embed=embed)
        return True

    async def draw_pack(self, interaction: discord.Interaction, count: int, member: discord.Member) -> int:
        """`count` tirages normaux d'un coup, résumés dans une seule carte (réponse déjà différée).
        Retourne le nombre de tirages ratés (AniList en panne), à rembourser."""
        language = await self.bot.guild_settings.language(member.guild.id)
        drawn = []
        for _ in range(count):
            rarity = roll_rarity()
            result = await self._draw_one(member, rarity, interaction.channel)
            if result is not None:
                drawn.append((rarity, *result))

        if drawn:
            drawn.sort(key=lambda item: RARITIES.index(item[0]))  # les plus rares d'abord
            best_rarity, best = drawn[0][0], drawn[0][1]
            lines = [f"{rarity.emoji} **{character.name}** — *{character.anime or '?'}*"
                     + (f" ({t(language, 'gacha.pack_duplicate')})" if copies > 1 else " 🆕")
                     for rarity, character, _, copies, _ in drawn]
            embed = discord.Embed(title=t(language, "gacha.pack_title", count=len(drawn), name=member.display_name),
                                  description="\n".join(lines), color=best_rarity.color)
            xp = sum(item[4] for item in drawn)
            if xp:
                embed.set_footer(text=f"+{xp} XP")
            if best.image:
                embed.set_thumbnail(url=best.image)
            await interaction.followup.send(embed=embed)

        return count - len(drawn)
