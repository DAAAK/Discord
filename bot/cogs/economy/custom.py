"""Articles personnalisés par le membre : couleur de pseudo (rôle personnel) et crime de l'affiche WANTED."""
import re

import discord

CRIME_MAX = 60
HEX = re.compile(r"^#?([0-9a-fA-F]{6})$")


class EffectFailed(Exception):
    """L'article n'a pas pu être donné : l'achat est remboursé. `key` : message à afficher (ou None)."""

    def __init__(self, key: str | None):
        super().__init__(key)
        self.key = key


def parse_color(text: str) -> int | None:
    """« #ff8800 » ou « ff8800 » → 0xFF8800 ; None si ce n'est pas une couleur."""
    match = HEX.match(text.strip())
    if match is None:
        return None
    return int(match.group(1), 16) or 0x010101  # 0 = « pas de couleur » pour Discord


def clean_crime(text: str) -> str | None:
    """Le crime sur une seule ligne, sans espaces en trop ; None s'il est vide ou trop long."""
    crime = " ".join(text.split())
    return crime if 2 <= len(crime) <= CRIME_MAX else None


async def give_color(bot, member: discord.Member, color: int) -> None:
    """Crée (ou recolore) le rôle de couleur personnel du membre, placé juste sous le rôle du bot
    pour que sa couleur passe avant celle des autres rôles."""
    guild = member.guild
    role_id = (await bot.database.get_perks(guild.id, member.id))["colorroleid"]
    role = guild.get_role(role_id) if role_id else None

    try:
        if role is None:
            role = await guild.create_role(name=f"🎨 {member.display_name}"[:100], colour=discord.Colour(color),
                                           reason="Boutique : couleur de pseudo")
            await bot.database.set_color_role(guild.id, member.id, role.id)
            try:
                await role.edit(position=max(1, guild.me.top_role.position - 1))
            except discord.HTTPException:
                pass  # le rôle reste en bas : sa couleur peut être cachée par un autre rôle coloré
        else:
            await role.edit(colour=discord.Colour(color), reason="Boutique : couleur de pseudo")
        if role not in member.roles:
            await member.add_roles(role, reason="Boutique : couleur de pseudo")
    except discord.HTTPException as error:
        print(f"⚠️ Boutique : couleur impossible pour {member} ({error})")
        raise EffectFailed("economy.role_forbidden") from error
