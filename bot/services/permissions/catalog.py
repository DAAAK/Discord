import json
from dataclasses import dataclass
from pathlib import Path

# Le catalogue est partagé avec le site d'administration (web/) : une seule source.
# bot/services/permissions/catalog.py -> racine du repo = 3 niveaux au-dessus du package
CATALOG_PATH = Path(__file__).resolve().parents[3] / "shared" / "modules.json"
_CATALOG = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

# PERMISSIONS : nom discord.py -> (libellé, pourquoi)
PERMISSIONS: dict[str, tuple[str, str]] = {
    name: (value["label"], value["reason"]) for name, value in _CATALOG["permissions"].items()
}

# Permissions demandées à l'installation, nécessaires quel que soit le module.
BASE_PERMISSIONS: list[str] = list(_CATALOG["basePermissions"])

# Réglages par défaut de chaque module (XP, bienvenue...), modifiables sur le site.
DEFAULT_OPTIONS: dict[str, dict] = _CATALOG["options"]

# Cogs toujours actifs, quels que soient les modules choisis.
CORE_COGS: set[str] = set(_CATALOG["coreCogs"])


@dataclass(frozen=True)
class Module:
    key: str
    label: str
    emoji: str
    description: str
    cogs: tuple[str, ...]
    permissions: tuple[str, ...] = ()
    channel: str | None = None  # libellé du salon associé, si le module en utilise un


MODULES: dict[str, Module] = {
    item["key"]: Module(
        key=item["key"],
        label=item["label"],
        emoji=item["emoji"],
        description=item["description"],
        cogs=tuple(item["cogs"]),
        permissions=tuple(item["permissions"]),
        channel=item["channel"],
    )
    for item in _CATALOG["modules"]
}


def module_for_cog(cog_name: str) -> Module | None:
    for module in MODULES.values():
        if cog_name in module.cogs:
            return module

    return None


# Textes anglais (libellés des modules, réglages par défaut), pour les serveurs réglés en anglais.
_LOCALIZED: dict[str, dict] = _CATALOG.get("localized", {})


def default_options(module_key: str, language: str) -> dict:
    """Réglages par défaut d'un module, dans la langue du serveur."""
    translated = _LOCALIZED.get(language, {}).get("options", {}).get(module_key, {})

    return {**DEFAULT_OPTIONS.get(module_key, {}), **translated}


def module_label(module: Module, language: str) -> str:
    return _LOCALIZED.get(language, {}).get("modules", {}).get(module.key, {}).get("label", module.label)
