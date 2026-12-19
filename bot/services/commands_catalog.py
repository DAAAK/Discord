from dataclasses import dataclass

from discord import app_commands

from services.permissions import MODULES, module_for_cog


@dataclass(frozen=True)
class CommandInfo:
    """Une slash command telle qu'elle existe dans le code du bot."""

    name: str
    description: str
    module: str | None  # clé du module (shared/modules.json), None pour /setup, /permissions...
    staff: bool  # réservée aux membres qui ont une permission (cachée aux autres sur Discord)


def _order(info: CommandInfo) -> tuple[int, str]:
    keys = list(MODULES)
    return (keys.index(info.module) if info.module in keys else -1, info.name)


def list_commands(tree: app_commands.CommandTree) -> list[CommandInfo]:
    """Toutes les commandes du bot, rangées par module puis par nom."""
    result = []

    for command in tree.walk_commands():
        if isinstance(command, app_commands.Group):
            continue

        root = command.root_parent or command
        module = module_for_cog(type(command.binding).__name__) if command.binding else None

        result.append(CommandInfo(
            name=command.qualified_name,
            description=command.description,
            module=module.key if module else None,
            staff=root.default_permissions is not None,
        ))

    return sorted(result, key=_order)
