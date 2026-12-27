"""/draft [adversaire] [mise] : draft à l'aveugle contre le bot (adversaire vide) ou contre un membre."""
import discord
from discord import app_commands

from services.economy import coins, place_bet
from services.i18n import t
from utils.checks import channel_only

from .challenge import DraftChallengeView
from .pool import draft_pool, draft_weights
from .rules import BOT, MIN_POOL, Draft
from .view import DraftView


class DraftCommand:

    @app_commands.command(name="draft", description="Draft à l'aveugle : place chaque perso sur une stat, puis affronte ton adversaire.")
    @app_commands.describe(adversaire="Membre à défier (vide = jouer contre le bot)",
                           mise="Pièces misées : le gagnant remporte la mise")
    @channel_only("games")
    async def draft(self, interaction: discord.Interaction, adversaire: discord.Member | None = None,
                    mise: app_commands.Range[int, 1, 1_000_000_000] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        error = None
        if adversaire is not None and adversaire.id == interaction.user.id:
            error = t(language, "draft.self")
        elif adversaire is not None and adversaire.bot:
            error = t(language, "draft.no_bot")
        pool = [] if error else await draft_pool(self.bot, interaction.guild_id)
        if error is None and len(pool) < MIN_POOL:
            error = t(language, "draft.too_few", count=len(pool), min=MIN_POOL)
        if error:
            await interaction.response.send_message(error, ephemeral=True)
            return

        weights = await draft_weights(self.bot, interaction.guild_id)
        options = mise and await place_bet(self.bot, interaction, mise)
        if mise and options is None:
            return

        if adversaire is None:
            members = {interaction.user.id: interaction.user}
            game = DraftView(self, Draft(pool, [interaction.user.id, BOT], weights=weights), members, language, mise, options or None)
            await interaction.response.send_message(embed=game.embed(), view=game)
            game.message = await interaction.original_response()
            return

        challenge = DraftChallengeView(self, interaction.user, adversaire, pool, language, mise, options or None, weights)
        bet = t(language, "draft.challenge_bet", amount=coins(mise, options)) if mise else ""
        embed = discord.Embed(title=t(language, "draft.title"), color=discord.Color.blurple(), description=t(
            language, "draft.challenge", challenger=interaction.user.mention, opponent=adversaire.mention, bet=bet))
        await interaction.response.send_message(content=adversaire.mention, embed=embed, view=challenge)
        challenge.message = await interaction.original_response()
