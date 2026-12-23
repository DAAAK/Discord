import discord
from discord import app_commands

from services.economy import place_bet
from utils.checks import channel_only

from .blackjack_view import BlackjackView
from .cards import hand_value


class BlackjackCommand:

    @app_commands.command(name="blackjack", description="Blackjack contre le bot : approche-toi de 21 sans dépasser.")
    @app_commands.describe(mise="Pièces misées : doublées si tu bats le croupier, encore plus avec un blackjack d'entrée")
    @channel_only("games")
    async def blackjack(self, interaction: discord.Interaction,
                        mise: app_commands.Range[int, 1, 1_000_000_000]) -> None:
        options = await place_bet(self.bot, interaction, mise)
        if options is None:
            return

        language = await self.bot.guild_settings.language(interaction.guild_id)
        view = BlackjackView(self, interaction, mise, options, language)
        await interaction.response.send_message(embed=view.embed(), view=view, files=view.files())
        view.message = await interaction.original_response()

        # Blackjack d'entrée (joueur ou croupier) : la partie est déjà jouée. Comme au casino, le croupier
        # regarde tout de suite sa carte cachée : on ne joue pas une main déjà perdue.
        if hand_value(view.hand) == 21 or hand_value(view.dealer) == 21:
            await view.finish(None)
