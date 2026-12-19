import json
import re
from pathlib import Path

import discord

from services.permissions.catalog import BASE_PERMISSIONS, CATALOG_PATH, CORE_COGS, MODULES, PERMISSIONS, module_for_cog
from services.permissions.checker import minimal_invite_permissions, required_for

BOT_DIR = Path(__file__).resolve().parents[1]
RAW = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _cog_classes() -> set[str]:
    pattern = re.compile(r"^class (\w+)\([^)]*?commands\.Cog\b", re.MULTILINE)
    return {name for path in (BOT_DIR / "cogs").rglob("*.py") for name in pattern.findall(path.read_text(encoding="utf-8"))}


def test_permission_bits_match_discord():
    # Le site calcule le lien d'invitation avec ces bits : ils doivent être exacts.
    for name, value in RAW["permissions"].items():
        assert int(value["bit"]) == getattr(discord.Permissions, name).flag, name


def test_modules_reference_known_permissions_and_cogs():
    cogs = _cog_classes()
    for module in MODULES.values():
        assert set(module.permissions) <= set(PERMISSIONS), module.key
        assert set(module.cogs) <= cogs, f"{module.key}: cog inconnu"
    assert set(BASE_PERMISSIONS) <= set(PERMISSIONS)
    assert CORE_COGS <= cogs


def test_each_cog_belongs_to_one_module():
    for module in MODULES.values():
        for cog in module.cogs:
            assert module_for_cog(cog) is module


def test_required_permissions_have_no_duplicates():
    names = required_for(MODULES)
    assert len(names) == len(set(names))
    assert names[: len(BASE_PERMISSIONS)] == BASE_PERMISSIONS


def test_invite_permissions_are_minimal():
    base = minimal_invite_permissions()
    assert not base.administrator and not base.ban_members
    assert minimal_invite_permissions(["moderation"]).ban_members


def test_option_placeholders_are_documented():
    for text in (RAW["options"]["xp"]["levelUpMessage"], RAW["options"]["welcome"]["joinMessage"]):
        for placeholder in re.findall(r"\{\w+\}", text):
            assert placeholder in RAW["placeholders"]
