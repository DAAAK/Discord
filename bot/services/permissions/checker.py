import discord

from services.permissions.catalog import BASE_PERMISSIONS, MODULES, PERMISSIONS

PermissionTarget = discord.Guild | discord.abc.GuildChannel


def _resolved(target: PermissionTarget) -> discord.Permissions:
    if isinstance(target, discord.Guild):
        return target.me.guild_permissions

    return target.permissions_for(target.guild.me)


def check_permissions(target: PermissionTarget, names) -> list[tuple[str, bool]]:
    """Retourne [(permission, possédée ?)] pour le serveur ou un salon précis."""
    permissions = _resolved(target)

    return [(name, getattr(permissions, name)) for name in names]


def missing_permissions(target: PermissionTarget, names) -> list[str]:
    return [name for name, ok in check_permissions(target, names) if not ok]


def required_for(module_keys) -> list[str]:
    """Permissions de base + celles des modules choisis, sans doublon."""
    names = list(BASE_PERMISSIONS)

    for key in module_keys:
        for name in MODULES[key].permissions:
            if name not in names:
                names.append(name)

    return names


def minimal_invite_permissions(module_keys=()) -> discord.Permissions:
    """Permissions à demander dans le lien d'invitation (le strict minimum)."""
    return discord.Permissions(**{name: True for name in required_for(module_keys)})


def permission_lines(guild: discord.Guild, enabled_modules) -> list[str]:
    """Une ligne par permission connue : OK, Manquante ou Non nécessaire."""
    needed = set(required_for(enabled_modules))
    permissions = guild.me.guild_permissions
    lines = []

    for name, (label, reason) in PERMISSIONS.items():
        has = getattr(permissions, name)

        if name not in needed:
            status = "✅ OK" if has else "➖ Non nécessaire"
        else:
            status = "✅ OK" if has else "❌ **Manquante**"

        lines.append(f"{status} — **{label}** · _{reason}_")

    return lines
