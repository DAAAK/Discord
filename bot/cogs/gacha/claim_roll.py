"""/gacha (et ses variantes : lancer gratuit, tirer sans attendre) : le perso tiré s'affiche avec le bouton
Claim, ou avec son propriétaire s'il est déjà pris (pièces pour lui et lot de consolation)."""
import discord

from services.economy import coins, economy_options
from services.gods import with_bonus
from services.i18n import t
from services.quests import track

from .affinity import affinity_pick
from .claim import ClaimButton, claim_cooldown, claim_priority
from .rarity import Rarity
from .roll import card_embed
from .tiers import anime_bonus, anime_holder, tier_label


class GachaClaimMixin:

    async def roll_for_claim(self, interaction: discord.Interaction, rarity: Rarity, rolls_left: str | None) -> bool:
        """/gacha : affiche le perso tiré avec le bouton Claim, ou à qui il appartient déjà (réponse déjà
        différée). `rolls_left` : ligne « tirages restants ». False si AniList ne répond pas (le membre est prévenu)."""
        roller, guild_id = interaction.user, interaction.guild_id
        language = await self.bot.guild_settings.language(guild_id)
        lucky = await affinity_pick(self.bot, guild_id, roller.id, rarity)  # palier : un perso de son anime
        picked = lucky or await self._pick(guild_id, rarity, free_only=False)
        if picked is None:
            await interaction.followup.send(t(language, "gacha.unavailable"), ephemeral=True)
            return False

        character, rank = picked
        await track(self.bot, guild_id, roller.id, "roll", 1, getattr(interaction, "channel", None))
        owner = await self.bot.database.gacha_owner(guild_id, character.id)
        if owner is not None:
            lines = [t(language, "gacha.owned_by", user=f"<@{owner}>")] + await self._taken_coins(roller, owner, language,
                                                                                               character.anime)
            await interaction.followup.send(embed=card_embed(character, rarity, rank, language, lines, rolls_left))
            return True

        priority = await claim_priority(self.bot, guild_id)
        lines = [t(language, "gacha.claim_hint", user=roller.mention, seconds=priority) if priority
                 else t(language, "gacha.claim_hint_open")]
        if lucky:
            lines.insert(0, t(language, "tiers.affinity_hit", anime=character.anime))
        if (holder := await anime_holder(self.bot, guild_id, character.anime)) and holder[0] != roller.id:
            lines.append(t(language, "tiers.holder_hint", user=f"<@{holder[0]}>", anime=character.anime,
                           tier=tier_label(language, holder[1]), seconds=holder[2]))
        if cooldown := await claim_cooldown(self.bot, guild_id, roller.id):  # le délai avant son prochain claim
            next_at = await self.bot.database.next_gacha_claim(guild_id, roller.id, cooldown)
            lines.append(t(language, "gacha.claim_next", user=roller.mention, when=f"<t:{int(next_at.timestamp())}:R>")
                         if next_at else t(language, "gacha.claim_ready", user=roller.mention))
        view = ClaimButton.view(character.id, rarity, rank, roller.id, language)
        await interaction.followup.send(embed=card_embed(character, rarity, rank, language, lines, rolls_left), view=view)
        return True

    async def _taken_coins(self, roller: discord.Member, owner: int, language: str, anime: str | None = None) -> list[str]:
        """Perso déjà pris : pièces pour son propriétaire (sa carte est populaire, + royalties de son palier sur
        l'anime) et lot de consolation."""
        economy = await economy_options(self.bot, roller.guild.id)
        options = await self.bot.guild_settings.options(roller.guild.id, "gacha")
        owner_coins = await with_bonus(self.bot, roller.guild.id, owner, "owner", options["takenOwnerCoins"])  # Sram
        owner_coins += await anime_bonus(self.bot, roller.guild.id, owner, anime, "Royalty")
        gifts = [(owner, owner_coins, "gacha.owner_coins")]
        if owner != roller.id:
            gifts.append((roller.id, options["takenRollerCoins"], "gacha.roller_coins"))
        lines = []
        for user_id, amount, key in gifts if economy else []:
            if amount > 0:
                await self.bot.database.add_coins(roller.guild.id, user_id, amount)
                lines.append(t(language, key, user=f"<@{user_id}>", amount=coins(amount, economy)))
        return lines
