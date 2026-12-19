"""/slots : trois rouleaux qui s'arrêtent l'un après l'autre. Trois pareils : ×2 à ×10, jackpot 💎 ×50,
une paire : ×1,5. Le bot garde environ 11 % des mises sur la durée (tests/test_casino.py)."""
import asyncio
import random

import discord
from discord import app_commands

from services.economy import pay_back, place_bet
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

# (symbole, poids sur chaque rouleau, gain pour trois pareils)
SYMBOLS = (("🍥", 7, 2), ("🍙", 6, 3), ("🌸", 5, 4), ("🐉", 3, 6), ("⚔️", 2, 10), ("💎", 1, 50))
PAIR = 1.5
JACKPOT = "💎"
FRAME_SECONDS = 0.8
PAYTABLE = "  ".join(f"{symbol}×{gain}" for symbol, _, gain in SYMBOLS)


def spin() -> list[str]:
    return random.choices([s for s, _, _ in SYMBOLS], weights=[w for _, w, _ in SYMBOLS], k=3)


def multiplier(reels: list[str]) -> float:
    if len(set(reels)) == 1:
        return next(gain for symbol, _, gain in SYMBOLS if symbol == reels[0])
    return PAIR if len(set(reels)) == 2 else 0


def frame(reels: list[str], stopped: int) -> str:
    """Les `stopped` premiers rouleaux arrêtés, les autres tournent encore (symboles au hasard)."""
    shown = reels[:stopped] + spin()[stopped:]
    return "🎰 **|** " + " **|** ".join(shown) + " **|**"


def result_text(language: str, reels: list[str]) -> str:
    gain = multiplier(reels)
    if gain == 0:
        return t(language, "games.slots_nothing")
    if gain == PAIR:
        return t(language, "games.slots_pair", gain=_pair())
    return t(language, "games.slots_jackpot" if reels[0] == JACKPOT else "games.slots_triple", gain=gain)


def _pair() -> str:
    return f"{PAIR:g}".replace(".", ",")


class SlotsCommand:

    @app_commands.command(name="slots", description="Machine à sous : trois symboles pareils pour gagner gros.")
    @app_commands.describe(mise="Pièces misées : ×2 à ×10 avec trois pareils, ×50 pour le jackpot 💎")
    @channel_only("games")
    async def slots(self, interaction: discord.Interaction, mise: app_commands.Range[int, 1, 1_000_000_000]) -> None:
        options = await place_bet(self.bot, interaction, mise)
        if options is None:
            return

        language = await self.bot.guild_settings.language(interaction.guild_id)
        reels = spin()
        embed = discord.Embed(title="🎰 Slots", description=frame(reels, 0), color=0x9B59B6)
        embed.set_footer(text=t(language, "games.slots_paytable", table=PAYTABLE, pair=_pair()))
        await interaction.response.send_message(embed=embed)

        for stopped in (1, 2):  # les rouleaux s'arrêtent un par un
            await asyncio.sleep(FRAME_SECONDS)
            embed.description = frame(reels, stopped)
            await _edit(interaction, embed)

        await asyncio.sleep(FRAME_SECONDS)
        line = await pay_back(self.bot, interaction.guild_id, interaction.user.id, mise, int(mise * multiplier(reels)),
                              options, language)
        embed.description = f"{frame(reels, 3)}\n\n{result_text(language, reels)}\n{line}"
        replay = await ReplayView.create(self, self.slots, interaction.guild_id, mise=mise)
        replay.message = await _edit(interaction, embed, replay)


async def _edit(interaction: discord.Interaction, embed: discord.Embed, view=None):
    try:
        return await interaction.edit_original_response(embed=embed, view=view)
    except discord.HTTPException:
        return None
