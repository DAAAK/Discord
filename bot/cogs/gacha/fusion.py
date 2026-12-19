import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from .anilist import AniListUnavailable, character_at
from .rarity import BY_KEY, RARITIES, Rarity, roll_rank
from .roll import card_embed

FUSION_COST = 5  # doublons d'une rareté pour un perso de la rareté au-dessus

# Mythique : rien au-dessus, on ne peut pas fusionner
FUSIBLE = [rarity for rarity in RARITIES if rarity is not RARITIES[0]]


def upgrade(rarity: Rarity) -> Rarity:
    """La rareté juste au-dessus (RARITIES va de la plus rare à la plus commune)."""
    return RARITIES[RARITIES.index(rarity) - 1]


class GachaFusionCommand:

    @app_commands.command(name="fusion",
                          description="Fusionne 5 doublons d'une rareté en un perso garanti de la rareté au-dessus.")
    @app_commands.describe(rarete="La rareté des doublons à fusionner")
    @app_commands.choices(rarete=[
        app_commands.Choice(name=f"{rarity.label} → {upgrade(rarity).label}", value=rarity.key) for rarity in FUSIBLE
    ])
    @channel_only("gacha")
    async def fusion(self, interaction: discord.Interaction, rarete: app_commands.Choice[str]) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        source = BY_KEY[rarete.value]
        target = upgrade(source)

        owned = await self.bot.database.count_gacha_duplicates(guild_id, member.id, source.key)
        if owned < FUSION_COST:
            await interaction.response.send_message(
                t(language, "gacha.fusion_missing", count=owned, cost=FUSION_COST, rarity=source.name(language)),
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        rank = roll_rank(target)

        try:
            character = await character_at(rank)
        except AniListUnavailable as error:
            print(f"⚠️ Gacha (fusion) : AniList indisponible ({error})")
            await interaction.followup.send(t(language, "gacha.fusion_unavailable"), ephemeral=True)
            return

        copies = await self.bot.database.fuse_gacha_duplicates(guild_id, member.id, source.key, FUSION_COST, {
            "id": character.id, "name": character.name, "anime": character.anime, "image": character.image,
            "rarity": target.key, "rank": rank,
        })

        if copies is None:  # doublons échangés entre-temps
            await interaction.followup.send(
                t(language, "gacha.fusion_missing", count=0, cost=FUSION_COST, rarity=source.name(language)),
                ephemeral=True,
            )
            return

        xp = await self._reward(member, target.xp, interaction.channel)
        intro = t(language, "gacha.fusion_done", user=member.mention, cost=FUSION_COST,
                  source=f"{source.emoji} {source.name(language)}", target=f"{target.emoji} {target.name(language)}")
        await interaction.followup.send(intro, embed=card_embed(character, target, rank, copies, xp, None, language))
