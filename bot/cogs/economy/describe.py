"""Ce que donne un article, en une ligne (sous son nom dans /shop)."""
from cogs.gacha.rarity import BY_KEY
from services.i18n import t


def _times(item: dict) -> str:
    return f"×{item['amount'] / 100:g}"


def describe(item: dict, language: str) -> str:
    kind, hours, amount = item["kind"], item["durationhours"], item["amount"]
    if kind == "role":
        role = f"<@&{item['roleid']}>"
        return t(language, "economy.item_role_hours", role=role, hours=hours) if hours \
            else t(language, "economy.item_role", role=role)
    if kind == "xp_boost":
        return t(language, "economy.item_xp_boost", multiplier=_times(item), hours=hours)
    if kind == "coin_boost":
        return t(language, "economy.item_coin_boost", multiplier=_times(item), hours=hours)
    if kind == "xp_pack":
        return t(language, "economy.item_xp_pack", xp=amount)
    if kind in ("gacha_pack", "daily_double"):
        return t(language, f"economy.item_{kind}", count=amount)
    if kind == "gacha":
        rarity = BY_KEY[item["rarity"]]
        return t(language, "economy.item_gacha", rarity=f"{rarity.emoji} {rarity.name(language)}")
    if kind == "badge":
        return t(language, "economy.item_badge", badge=item["emoji"])
    return t(language, f"economy.item_{kind}")
