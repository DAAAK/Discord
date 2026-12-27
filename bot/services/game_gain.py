"""Le gain d'un jeu à afficher sous le résultat, plafond du jour compris (même message pour tous les jeux)."""
from services.economy import coins, gained_text
from services.i18n import t


def game_gain_text(language: str, gained: int, options: dict | None, key: str, balance: int | None = None) -> str:
    """Après `reward_game(…, key)` : « 💰 +15 🪙 (solde : 251 🪙) », « 🔒 plafond de gains du jour atteint » si le
    plafond (`gameDailyCap`) a tout bloqué, ou rien (économie désactivée, ou ce jeu ne rapporte rien : réglage à 0)."""
    if not options or options.get(key, 0) <= 0:
        return ""
    if not gained:
        return t(language, "economy.game_capped")
    if balance is None:
        return gained_text(language, gained, options)
    return t(language, "economy.gained_balance", amount=coins(gained, options), balance=coins(balance, options))


async def game_gain_line(bot, member, language: str, gained: int, options: dict | None, key: str) -> str:
    """Comme game_gain_text, avec le solde du membre relu après le gain (toujours à jour)."""
    balance = await bot.database.get_balance(member.guild.id, member.id) if gained and options else None
    return game_gain_text(language, gained, options, key, balance)
