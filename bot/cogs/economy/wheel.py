import asyncio
import random

import discord
from discord import app_commands

from services.economy import economy_options
from services.i18n import t

from .prizes import WHEEL, give_coins, give_item, spin_wheel, wheel_coins

FRAMES = 5  # images de l'animation (la roue ralentit)
FRAME_SECONDS = 0.8


def wheel_frame(index: int) -> str:
    """La case pointée au milieu, avec ses voisines : « 🪙  ▶ 💰 ◀  💵 »."""
    size = len(WHEEL)
    left, middle, right = (WHEEL[(index + offset) % size][0] for offset in (-1, 0, 1))
    return f"{left}  ▶ {middle} ◀  {right}"


def stops(start: int, target: int) -> list[int]:
    """Cases montrées pendant l'animation : deux tours puis de moins en moins vite jusqu'à `target`."""
    size = len(WHEEL)
    total = size * 2 + (target - start) % size
    eased = (1 - (1 - k / FRAMES) ** 2 for k in range(1, FRAMES + 1))  # grands pas au début, petits à la fin
    return [(start + round(total * fraction)) % size for fraction in eased]


class WheelCommand:

    @app_commands.command(name="roue", description="Tourne la roue de la fortune : un tour gratuit par jour, d'autres à la boutique.")
    async def wheel(self, interaction: discord.Interaction) -> None:
        guild_id, member = interaction.guild_id, interaction.user
        language = await self.bot.guild_settings.language(guild_id)
        options = await economy_options(self.bot, guild_id)
        if options is None:
            await interaction.response.send_message(t(language, "economy.disabled"), ephemeral=True)
            return

        spin = await self.bot.database.take_spin(guild_id, member.id)
        if not isinstance(spin, tuple):  # plus de tour : l'heure du prochain tour gratuit
            when = f"<t:{int(spin.timestamp())}:R>"
            await interaction.response.send_message(t(language, "economy.wheel_wait", when=when), ephemeral=True)
            return

        free, spins_left = spin
        target = spin_wheel()
        start = random.randrange(len(WHEEL))
        embed = discord.Embed(title=t(language, "economy.wheel_title"), color=0xF1C40F,
                              description=t(language, "economy.wheel_spinning", frame=wheel_frame(start)))
        await interaction.response.send_message(embed=embed)
        for index in stops(start, target)[:-1]:
            await asyncio.sleep(FRAME_SECONDS)
            embed.description = t(language, "economy.wheel_spinning", frame=wheel_frame(index))
            await interaction.edit_original_response(embed=embed)
        await asyncio.sleep(FRAME_SECONDS)

        emoji, prize, _ = WHEEL[target]
        amount = wheel_coins(prize, options)
        found = await give_item(self.bot, interaction, member, prize, language) if not amount else None
        if found is None:  # case de pièces, ou objet impossible ici : des pièces à la place
            found = await give_coins(self.bot, member, amount or options["wheelCoins"], options, language)

        key = "economy.wheel_jackpot" if prize == "jackpot" else "economy.wheel_won"
        embed.description = f"{wheel_frame(target)}\n\n{t(language, key, user=member.mention, prize=found)}"
        embed.set_footer(text=t(language, "economy.wheel_free" if free else "economy.wheel_bought", count=spins_left))
        await interaction.edit_original_response(embed=embed)
