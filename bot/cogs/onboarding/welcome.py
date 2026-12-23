import discord
from discord.ext import commands

from services.permissions import permission_lines

from .views import WelcomeView

PREFERRED_NAMES = ("bienvenue", "welcome", "general", "général", "bot", "commandes")


def welcome_embed(guild: discord.Guild) -> discord.Embed:
    embed = discord.Embed(
        title="👋 Bienvenue !",
        description=(
            "Merci de m'avoir ajouté !\n\n"
            "Je suis un bot personnalisable. Tu peux choisir les fonctionnalités "
            "que tu souhaites utiliser sur ton serveur.\n\n"
            "Pour commencer, configure ton serveur avec le bouton ci-dessous "
            "ou la commande `/config`."
        ),
        color=discord.Color.blurple(),
    )

    embed.add_field(
        name="🔎 Vérification des permissions",
        value="\n".join(permission_lines(guild, [])),
        inline=False,
    )
    embed.set_footer(text="Seuls les membres avec « Gérer le serveur » peuvent me configurer.")

    return embed


def _can_post(channel: discord.TextChannel) -> bool:
    permissions = channel.permissions_for(channel.guild.me)

    return permissions.view_channel and permissions.send_messages and permissions.embed_links


def find_welcome_channel(guild: discord.Guild) -> discord.TextChannel | None:
    """Salon système du serveur, sinon un salon au nom évident, sinon le premier accessible."""
    if guild.system_channel and _can_post(guild.system_channel):
        return guild.system_channel

    channels = [channel for channel in guild.text_channels if _can_post(channel)]

    for channel in channels:
        if any(name in channel.name.lower() for name in PREFERRED_NAMES):
            return channel

    return channels[0] if channels else None


class WelcomeMixin:

    bot: commands.Bot

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        print(f"➕ Ajouté sur {guild.name} ({guild.id}).")

        embed = welcome_embed(guild)
        channel = find_welcome_channel(guild)

        if channel is not None:
            try:
                await channel.send(embed=embed, view=WelcomeView())
                return
            except discord.HTTPException as error:
                print(f"⚠️ Message de bienvenue impossible dans #{channel}: {error}")

        # Aucun salon utilisable : on prévient le propriétaire en message privé.
        owner = guild.owner or await self._fetch_owner(guild)

        if owner is None:
            return

        embed.description += f"\n\n_Je n'ai trouvé aucun salon où écrire sur **{guild.name}**._"

        try:
            await owner.send(embed=embed)
        except discord.HTTPException:
            print(f"⚠️ Impossible de prévenir le propriétaire de {guild.name}.")

    async def _fetch_owner(self, guild: discord.Guild) -> discord.Member | None:
        try:
            return await guild.fetch_member(guild.owner_id)
        except discord.HTTPException:
            return None
