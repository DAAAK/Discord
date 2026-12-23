import asyncio

import discord
from discord import app_commands

from services.economy import economy_options
from services.gods import with_bonus
from services.i18n import t
from services.quests import track
from services.images.wheel_image import FRAME_MS, FRAMES, wheel_gif

from .prizes import WHEEL, give_coins, give_item, spin_wheel, wheel_coins, wheel_labels

SPIN_SECONDS = FRAMES * FRAME_MS / 1000 + 0.5  # durée de l'animation, puis le lot s'affiche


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

        await interaction.response.defer()
        free, spins_left = spin
        target = spin_wheel()
        gif, still = await asyncio.to_thread(wheel_gif, wheel_labels(options, language), target)

        embed = discord.Embed(title=t(language, "economy.wheel_title"), color=0xF1C40F,
                              description=t(language, "economy.wheel_spinning", user=member.mention))
        embed.set_image(url="attachment://roue.gif")
        await interaction.edit_original_response(embed=embed, attachments=[discord.File(gif, "roue.gif")])
        await asyncio.sleep(SPIN_SECONDS)

        _, prize, _ = WHEEL[target]
        amount = await with_bonus(self.bot, guild_id, member.id, "wheel", wheel_coins(prize, options))  # Enutrof
        found = await give_item(self.bot, interaction, member, prize, language) if not amount else None
        if found is None:  # case de pièces, ou objet impossible ici : des pièces à la place
            found = await give_coins(self.bot, member, amount or options["wheelCoins"], options, language)

        await self.bot.database.log_reward(guild_id, member.id, "wheel", found)
        key = "economy.wheel_jackpot" if prize == "jackpot" else "economy.wheel_won"
        embed.description = t(language, key, user=member.mention, prize=found)
        embed.set_image(url="attachment://roue.png")  # la roue arrêtée (le GIF ne reboucle pas)
        embed.set_footer(text=t(language, "economy.wheel_free" if free else "economy.wheel_bought", count=spins_left))
        await interaction.edit_original_response(embed=embed, attachments=[discord.File(still, "roue.png")])
        await track(self.bot, guild_id, member.id, "wheel", 1, interaction.channel)
