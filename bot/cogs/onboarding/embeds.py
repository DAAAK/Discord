import discord

from services.permissions import (
    BASE_PERMISSIONS,
    MODULES,
    PERMISSIONS,
    missing_permissions,
    permission_lines,
)

VOICE_PERMISSIONS = {"connect", "speak"}


def permissions_embed(guild: discord.Guild, modules: list[str]) -> discord.Embed:
    embed = discord.Embed(
        title="🔎 Permissions du bot",
        description="\n".join(permission_lines(guild, modules)),
        color=discord.Color.blurple(),
    )
    embed.set_footer(text="« Non nécessaire » : aucun module activé n'en a besoin.")

    return embed


def _line(prefix: str, name: str, channel=None) -> str:
    label, reason = PERMISSIONS[name]
    where = f" dans {channel.mention}" if channel else ""

    return f"{prefix} : il me manque **{label}**{where} → _{reason}_"


def module_warnings(guild: discord.Guild, modules: list[str], channels: dict[str, int]) -> list[str]:
    """Permissions manquantes avec la raison : une fois pour le général, puis par module."""
    warnings = [_line("⚙️ **Général**", name) for name in missing_permissions(guild, BASE_PERMISSIONS)]

    for key in modules:
        module = MODULES[key]
        prefix = f"{module.emoji} **{module.label}**"
        channel = guild.get_channel(channels.get(key, 0))

        # Le vocal se vérifie sur le serveur, le reste dans le salon choisi (s'il y en a un).
        voice = [name for name in module.permissions if name in VOICE_PERMISSIONS]
        text = [name for name in module.permissions if name not in VOICE_PERMISSIONS]

        warnings += [_line(prefix, name) for name in missing_permissions(guild, voice)]

        if channel is None:
            warnings += [_line(prefix, name) for name in missing_permissions(guild, text)]
        else:
            names = [*BASE_PERMISSIONS, *text]
            warnings += [_line(prefix, name, channel) for name in missing_permissions(channel, names)]

    return warnings


def summary_embed(guild: discord.Guild, modules: list[str], channels: dict[str, int], saved: bool) -> discord.Embed:
    embed = discord.Embed(
        title="✅ Serveur configuré" if saved else "Étape 3/3 — Récapitulatif",
        color=discord.Color.green() if saved else discord.Color.blurple(),
    )

    lines = []
    for key in modules:
        module = MODULES[key]
        channel_id = channels.get(key)
        suffix = f" → <#{channel_id}>" if channel_id else ""
        lines.append(f"{module.emoji} {module.label}{suffix}")

    embed.add_field(name="Modules activés", value="\n".join(lines) or "Aucun", inline=False)

    warnings = module_warnings(guild, modules, channels)
    embed.add_field(
        name="⚠️ Permissions manquantes" if warnings else "🔎 Permissions",
        value="\n".join(warnings)[:1024] if warnings else "Tout est en ordre ✅",
        inline=False,
    )

    if warnings:
        embed.set_footer(text="Utilise /permissions pour obtenir un lien qui ajoute ces permissions.")

    return embed
