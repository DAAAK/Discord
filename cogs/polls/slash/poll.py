import discord
from discord import app_commands

import config

from utils.checks import (
    has_required_role,
    channel_only,
)


class PollCommandMixin:

    EMOJIS: list[str]

    @app_commands.command(name="poll", description="Crée un sondage.")
    @app_commands.describe(
        question="Question du sondage",
        option1="Première réponse",
        option2="Deuxième réponse",
        option3="Troisième réponse",
        option4="Quatrième réponse",
        option5="Cinquième réponse",
    )
    @has_required_role()
    @channel_only(config.POLL_CHANNEL_ID)
    async def poll(
        self,
        interaction: discord.Interaction,
        question: str,
        option1: str,
        option2: str,
        option3: str | None = None,
        option4: str | None = None,
        option5: str | None = None,
    ) -> None:

        options = [
            option1,
            option2,
            option3,
            option4,
            option5,
        ]

        options = [option.strip() for option in options if option and option.strip()]

        question = question.strip()

        if not question:
            await interaction.response.send_message(
                "❌ La question ne peut pas être vide.", ephemeral=True
            )
            return

        description = "\n\n".join(
            f"{self.EMOJIS[index]}  **{option}**"
            for index, option in enumerate(options)
        )

        embed = discord.Embed(
            title=f"📊 {question}", description=description, color=discord.Color.blue()
        )

        embed.set_footer(text=f"Poll created by {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)

        message = await interaction.original_response()

        for index in range(len(options)):
            await message.add_reaction(self.EMOJIS[index])
