"""/slots : trois rouleaux qui s'arrêtent l'un après l'autre. Trois pareils : ×2 à ×10, jackpot 💎 ×50,
une paire : ×1,5 (jackpot et paire réglables sur le site : slotsJackpot, slotsPair en %). Avec ces valeurs,
le bot garde environ 11 % des mises sur la durée (tests/test_casino.py)."""
import asyncio
import random

import discord
from discord import app_commands

from services.bets import pay_back
from services.economy import place_bet
from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

# (symbole, poids sur chaque rouleau, gain pour trois pareils)
SYMBOLS = (("🍥", 7, 2), ("🍙", 6, 3), ("🌸", 5, 4), ("🐉", 3, 6), ("⚔️", 2, 10), ("💎", 1, 50))
JACKPOT = "💎"  # son gain vient du réglage slotsJackpot
FRAME_SECONDS = 0.8



def spin() -> list[str]:
    return random.choices([s for s, _, _ in SYMBOLS], weights=[w for _, w, _ in SYMBOLS], k=3)


def multiplier(reels: list[str], options: dict) -> float:
    if len(set(reels)) == 1:
        return options["slotsJackpot"] if reels[0] == JACKPOT else next(
            gain for symbol, _, gain in SYMBOLS if symbol == reels[0])
    return options["slotsPair"] / 100 if len(set(reels)) == 2 else 0


def paytable(options: dict) -> str:
    return "  ".join(f"{symbol}×{options['slotsJackpot'] if symbol == JACKPOT else gain}"
                     for symbol, _, gain in SYMBOLS)


def frame(reels: list[str], stopped: int) -> str:
    """Les `stopped` premiers rouleaux arrêtés, les autres tournent encore (symboles au hasard)."""
    shown = reels[:stopped] + spin()[stopped:]
    return "🎰 **|** " + " **|** ".join(shown) + " **|**"


def result_text(language: str, reels: list[str], options: dict) -> str:
    gain = multiplier(reels, options)
    if gain == 0:
        return t(language, "games.slots_nothing")
    if len(set(reels)) == 2:
        return t(language, "games.slots_pair", gain=_pair(options))
    return t(language, "games.slots_jackpot" if reels[0] == JACKPOT else "games.slots_triple", gain=gain)


def _pair(options: dict) -> str:
    return f"{options['slotsPair'] / 100:g}".replace(".", ",")


class SlotsCommand:

    @app_commands.command(name="slots", description="Machine à sous : trois symboles pareils pour gagner gros.")
    @app_commands.describe(mise="Pièces misées : ×2 à ×10 avec trois pareils, encore plus pour le jackpot 💎")
    @channel_only("games")
    async def slots(self, interaction: discord.Interaction, mise: app_commands.Range[int, 1, 1_000_000_000]) -> None:
        options = await place_bet(self.bot, interaction, mise)
        if options is None:
            return

        language = await self.bot.guild_settings.language(interaction.guild_id)
        reels = spin()
        embed = discord.Embed(title="🎰 Slots", description=frame(reels, 0), color=0x9B59B6)
        embed.set_footer(text=t(language, "games.slots_paytable", table=paytable(options), pair=_pair(options)))
        await interaction.response.send_message(embed=embed)

        for stopped in (1, 2):  # les rouleaux s'arrêtent un par un
            await asyncio.sleep(FRAME_SECONDS)
            embed.description = frame(reels, stopped)
            await _edit(interaction, embed)

        await asyncio.sleep(FRAME_SECONDS)
        line = await pay_back(self.bot, interaction.guild_id, interaction.user.id, mise, int(mise * multiplier(reels, options)),
                              options, language, getattr(interaction, "channel", None))
        embed.description = f"{frame(reels, 3)}\n\n{result_text(language, reels, options)}\n{line}"
        replay = await ReplayView.create(self, self.slots, interaction.guild_id, mise=mise)
        replay.message = await _edit(interaction, embed, replay)


async def _edit(interaction: discord.Interaction, embed: discord.Embed, view=None):
    try:
        return await interaction.edit_original_response(embed=embed, view=view)
    except discord.HTTPException:
        return None
