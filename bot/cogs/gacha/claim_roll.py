"""/gacha (et ses variantes : lancer gratuit, tirer sans attendre) : le perso tiré s'affiche avec le bouton
Claim, ou avec son propriétaire s'il est déjà pris (pièces pour lui et lot de consolation)."""
import discord

from services.economy import coins, economy_options
from services.i18n import t

from .claim import PRIORITY_SECONDS, ClaimButton
from .rarity import Rarity
from .roll import card_embed


class GachaClaimMixin:

    async def roll_for_claim(self, interaction: discord.Interaction, rarity: Rarity, cooldown: int | None) -> bool:
        """/gacha : affiche le perso tiré avec le bouton Claim, ou à qui il appartient déjà (réponse déjà
        différée). False si AniList ne répond pas (le membre est prévenu)."""
        roller, guild_id = interaction.user, interaction.guild_id
        language = await self.bot.guild_settings.language(guild_id)
        picked = await self._pick(guild_id, rarity, free_only=False)
        if picked is None:
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return False

        character, rank = picked
        next_roll = int(discord.utils.utcnow().timestamp()) + cooldown * 60 if cooldown else None
        owner = await self.bot.database.gacha_owner(guild_id, character.id)
        if owner is not None:
            lines = [t(language, "gacha.owned_by", user=f"<@{owner}>")] + await self._taken_coins(roller, owner, language)
            await interaction.followup.send(embed=card_embed(character, rarity, rank, language, lines, next_roll))
            return True

        lines = [t(language, "gacha.claim_hint", user=roller.mention, seconds=PRIORITY_SECONDS)]
        view = ClaimButton.view(character.id, rarity, rank, roller.id, language)
        await interaction.followup.send(embed=card_embed(character, rarity, rank, language, lines, next_roll), view=view)
        return True

    async def _taken_coins(self, roller: discord.Member, owner: int, language: str) -> list[str]:
        """Perso déjà pris : pièces pour son propriétaire (sa carte est populaire) et lot de consolation."""
        economy = await economy_options(self.bot, roller.guild.id)
        options = await self.bot.guild_settings.options(roller.guild.id, "gacha")
        gifts = [(owner, options["takenOwnerCoins"], "gacha.owner_coins")]
        if owner != roller.id:
            gifts.append((roller.id, options["takenRollerCoins"], "gacha.roller_coins"))
        lines = []
        for user_id, amount, key in gifts if economy else []:
            if amount > 0:
                await self.bot.database.add_coins(roller.guild.id, user_id, amount)
                lines.append(t(language, key, user=f"<@{user_id}>", amount=coins(amount, economy)))
        return lines
