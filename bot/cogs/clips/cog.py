"""/clip : coupe un passage d'un clip Medal et le poste dans le salon des clips (module Clips).
Pour choisir le passage en regardant la vidéo : la page « Clips » du site (même code, services/clips)."""
import discord
from discord import app_commands
from discord.ext import commands

from services.clips.errors import ClipError
from services.clips.post import post_clip
from services.i18n import t


class ClipsCog(commands.Cog):

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="clip", description="Coupe un passage d'un clip Medal et le poste dans le salon des clips.")
    @app_commands.describe(
        lien="Lien de partage du clip Medal (https://medal.tv/…)",
        debut="Début du passage à garder (ex. 0:12)",
        fin="Fin du passage à garder (ex. 0:27)",
        titre="Titre affiché avec le clip (sinon celui de Medal)",
    )
    @app_commands.guild_only()
    async def clip(self, interaction: discord.Interaction, lien: str, debut: str, fin: str,
                   titre: app_commands.Range[str, 1, 100] | None = None) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        await interaction.response.defer(ephemeral=True, thinking=True)  # découpe : jusqu'à une minute

        try:
            message = await post_clip(self.bot, interaction.guild, interaction.user, lien, debut, fin, titre,
                                      fallback=interaction.channel)
        except ClipError as error:
            await interaction.followup.send(t(language, error.key, **error.values), ephemeral=True)
            return

        await interaction.followup.send(t(language, "clip.done", channel=message.channel.mention, link=message.jump_url),
                                        ephemeral=True)
