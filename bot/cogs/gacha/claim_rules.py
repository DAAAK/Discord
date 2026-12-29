"""Qui peut claim et quand : priorité du lanceur (claimPrioritySeconds), priorité du plus gros collectionneur de
l'anime (bonus Priority de son palier), délai entre deux claims (moins Osamodas avec /dieu, et moins le bonus
ClaimCut du palier du membre sur l'anime du perso)."""
import math
import time

from services.gods import god_bonus
from services.i18n import t

from .tiers import anime_bonus, anime_holder, tier_label


async def claim_priority(bot, guild_id: int) -> int:
    """Secondes pendant lesquelles seul le lanceur peut claim (réglage du site, onglet Gacha ; 0 = personne)."""
    return (await bot.guild_settings.options(guild_id, "gacha"))["claimPrioritySeconds"]


async def claim_cooldown(bot, guild_id: int, user_id: int, anime: str | None = None) -> int:
    """Minutes entre deux claims pour ce membre (réglage du site, moins le bonus d'Osamodas avec /dieu, moins
    le bonus de palier si le perso claim est d'un anime qu'il collectionne)."""
    cooldown = (await bot.guild_settings.options(guild_id, "gacha"))["claimCooldownMinutes"]
    cooldown -= cooldown * await god_bonus(bot, guild_id, user_id, "claim") // 100
    return cooldown - cooldown * min(await anime_bonus(bot, guild_id, user_id, anime, "ClaimCut"), 100) // 100


async def priority_refusal(bot, guild_id: int, user_id: int, roller_id: int, started: float, anime: str | None,
                           language: str) -> str | None:
    """Le message à montrer si ce membre doit encore attendre pour claim, sinon None. Pendant leur priorité,
    le lanceur et le plus gros collectionneur de l'anime peuvent claim ; les autres attendent la fin des deux."""
    elapsed = time.time() - started
    roller_left = await claim_priority(bot, guild_id) - elapsed
    holder = await anime_holder(bot, guild_id, anime)
    holder_left = holder[2] - elapsed if holder else 0
    if (roller_left > 0 and user_id == roller_id) or (holder_left > 0 and user_id == holder[0]):
        return None
    if holder_left > 0:
        return t(language, "tiers.claim_holder", user=f"<@{holder[0]}>", anime=anime,
                 tier=tier_label(language, holder[1]), seconds=math.ceil(holder_left))
    if roller_left > 0:
        return t(language, "gacha.claim_priority", user=f"<@{roller_id}>", seconds=math.ceil(roller_left))
    return None
