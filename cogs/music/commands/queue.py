import discord

from discord import app_commands

import config
from utils.checks import channel_only


class QueueCommand:

    # =========================================================
    # QUEUE
    # =========================================================

    @app_commands.command(
        name="queue",
        description="Affiche la file d'attente.",
    )
    @channel_only(config.MUSIC_CHANNEL_ID)
    async def queue(
        self,
        interaction: discord.Interaction,
    ) -> None:

        if interaction.guild is None:
            await interaction.response.send_message(
                "❌ Commande indisponible.",
                ephemeral=True,
            )
            return

        state = self.get_state(interaction.guild.id)

        if state.current is None and not state.queue:
            await interaction.response.send_message(
                "📭 La file d'attente est vide.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="🎶 File d'attente",
            color=discord.Color.blurple(),
        )

        if state.current:

            current = state.current

            if current.webpage_url:
                current_text = f"[{current.title}]" f"({current.webpage_url})"
            else:
                current_text = f"**{current.title}**"

            embed.add_field(
                name="▶️ En cours",
                value=(
                    f"{current_text}\n"
                    f"`{self.format_duration(current.duration)}` "
                    f"• <@{current.requester_id}>"
                ),
                inline=False,
            )

        if state.queue:

            lines = []

            # Discord limite la taille
            # d'un field, donc max 10 affichés.
            for index, track in enumerate(state.queue[:10], start=1):

                lines.append(
                    f"`{index}.` "
                    f"**{track.title}** "
                    f"`{self.format_duration(track.duration)}`"
                )

            if len(state.queue) > 10:

                lines.append(
                    f"\n… et " f"{len(state.queue) - 10} " f"autre(s) morceau(x)."
                )

            embed.add_field(
                name="⏭️ À suivre",
                value="\n".join(lines),
                inline=False,
            )

        embed.set_footer(text=(f"{len(state.queue)} morceau(x) " "en attente"))

        await interaction.response.send_message(embed=embed)
