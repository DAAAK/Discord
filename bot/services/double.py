"""« Double ou rien » (article de la boutique) : le prochain gain dans un jeu est doublé.
Une charge est utilisée au premier gain : jeux sans mise (pendu, quiz, blind test…) ou bénéfice d'une mise gagnée."""
from services.i18n import t


async def double_gain(bot, guild_id: int, user_id: int, gain: int) -> int:
    """Ajoute encore `gain` pièces si le membre a une charge (utilisée) ; retourne ce bonus (0 sinon)."""
    if gain <= 0 or not await bot.database.use_double_win(guild_id, user_id):
        return 0
    await bot.database.add_coins(guild_id, user_id, gain)
    return gain


def double_text(language: str, extra: int, options: dict) -> str:
    """Ligne à ajouter sous le résultat quand une charge a servi (« +25 🪙 en plus »), ou rien."""
    from services.economy import coins  # import ici : services.economy importe déjà ce module
    return f"\n{t(language, 'economy.double_used', amount=coins(extra, options))}" if extra else ""
