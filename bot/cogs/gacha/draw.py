"""Tirer des persos (gacha exclusif : un perso n'a qu'un propriétaire par serveur).
/gacha passe par le bouton Claim (claim.py) ; les achats (premium, boutique, packs, fusion) donnent
directement un perso encore libre."""
import random

import discord

from services.i18n import t

from .anilist import AniListUnavailable, Character, character_at
from .rarity import RARITIES, Rarity, guild_chances, roll_rarity
from .roll import card_embed, xp_line

TRIES = 3  # persos demandés à AniList au plus pour en trouver un libre


def card_data(character: Character, rarity: Rarity, rank: int) -> dict:
    return {"id": character.id, "name": character.name, "anime": character.anime, "image": character.image,
            "rarity": rarity.key, "rank": rank}


class GachaDrawMixin:

    async def _pick(self, guild_id: int, rarity: Rarity, free_only: bool) -> tuple[Character, int] | None:
        """Un perso de cette rareté (`free_only` : seulement un perso que personne n'a sur ce serveur).
        None si AniList ne répond pas, ou s'il n'y a plus de perso libre."""
        database = self.bot.database
        taken = await database.taken_gacha_ranks(guild_id, rarity.first_rank, rarity.last_rank) if free_only else set()
        ranks = [rank for rank in range(rarity.first_rank, rarity.last_rank + 1) if rank not in taken]
        for rank in random.sample(ranks, min(TRIES, len(ranks))):
            try:
                character = await character_at(rank)
            except AniListUnavailable as error:
                print(f"⚠️ Gacha : AniList indisponible ({error})")
                return None
            # Le classement AniList bouge : un perso déjà pris peut avoir changé de place
            if not free_only or await database.gacha_owner(guild_id, character.id) is None:
                return character, rank
        return None

    async def _give(self, member: discord.Member, rarity: Rarity, channel, character: Character,
                    rank: int) -> int | None:
        """Donne le perso libre et son XP ; None s'il vient d'être pris par quelqu'un."""
        if not await self.bot.database.claim_gacha_card(member.guild.id, member.id, card_data(character, rarity, rank)):
            return None
        return await self._reward(member, rarity, channel)

    async def _draw_free(self, member: discord.Member, rarity: Rarity, channel):
        """(perso, rang, XP) donné directement ; None si impossible (AniList, plus de perso libre)."""
        picked = await self._pick(member.guild.id, rarity, free_only=True)
        xp = await self._give(member, rarity, channel, *picked) if picked else None
        return None if xp is None else (*picked, xp)

    async def draw(self, interaction: discord.Interaction, rarity: Rarity, cooldown: int | None,
                   member: discord.Member | None = None) -> bool:
        """Achat : donne un perso libre de cette rareté à `member` (par défaut : celui qui a cliqué) et
        l'affiche (réponse déjà différée). False si c'est impossible (le membre est prévenu)."""
        member = member or interaction.user
        language = await self.bot.guild_settings.language(member.guild.id)
        drawn = await self._draw_free(member, rarity, interaction.channel)

        if drawn is None:
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return False

        character, rank, xp = drawn
        lines = [t(language, "gacha.new")] + xp_line(xp)
        embed = card_embed(character, rarity, rank, language, lines)
        if member.id != interaction.user.id:
            embed.set_author(name=member.display_name, icon_url=member.display_avatar.url)
        await interaction.followup.send(embed=embed)
        return True

    async def draw_pack(self, interaction: discord.Interaction, count: int, member: discord.Member) -> int:
        """`count` persos libres d'un coup, résumés dans une seule carte (réponse déjà différée).
        Retourne le nombre de tirages ratés, à rembourser."""
        language = await self.bot.guild_settings.language(member.guild.id)
        drawn, chances = [], await guild_chances(self.bot, member.guild.id)
        for _ in range(count):
            rarity = roll_rarity(chances)
            if (result := await self._draw_free(member, rarity, interaction.channel)) is not None:
                drawn.append((rarity, *result))

        if drawn:
            drawn.sort(key=lambda item: RARITIES.index(item[0]))  # les plus rares d'abord
            best_rarity, best = drawn[0][0], drawn[0][1]
            lines = [f"{rarity.emoji} **{character.name}** — *{character.anime or '?'}* 🆕"
                     for rarity, character, _, _ in drawn]
            embed = discord.Embed(title=t(language, "gacha.pack_title", count=len(drawn), name=member.display_name),
                                  description="\n".join(lines), color=best_rarity.color)
            if xp := sum(item[3] for item in drawn):
                embed.set_footer(text=f"+{xp} XP")
            if best.image:
                embed.set_thumbnail(url=best.image)
            await interaction.followup.send(embed=embed)
        return count - len(drawn)
