"""Le gain d'un jeu à afficher sous le résultat, plafond du jour compris (même message pour tous les jeux)."""
from services.economy import gained_text
from services.i18n import t


def game_gain_text(language: str, gained: int, options: dict | None, key: str) -> str:
    """Après `reward_game(…, key)` : « 💰 +15 🪙 », « 🔒 plafond de gains du jour atteint » si le plafond
    (`gameDailyCap`) a tout bloqué, ou rien (économie désactivée, ou ce jeu ne rapporte rien : réglage à 0)."""
    if not options or options.get(key, 0) <= 0:
        return ""
    return gained_text(language, gained, options) if gained else t(language, "economy.game_capped")
