"""Fin des parties avec mise (pile ou face, dés, pierre-feuille-ciseaux contre le bot, casino) : la mise déjà
retirée est rendue, doublée ou perdue. Bonus des dieux (/dieu) : Ecaflip ou Iop sur le bénéfice, Sacrieur
rend une partie de ce qui est perdu. Rubilax commente parfois une mise perdue."""
from services.double import double_gain, double_text
from services.economy import coins
from services.gods import god_bonus, god_line
from services.i18n import t
from services.quests import track
from services.rubilax import failure_quip


async def _god_extra(bot, guild_id: int, user_id: int, profit: int, power: str, options: dict,
                     language: str) -> tuple[int, str]:
    """(pièces en plus, ligne à afficher) : bonus de dieu sur un bénéfice, ou Sacrieur sur une perte."""
    god = {"casino": "ecaflip", "rps": "iop"}[power] if profit > 0 else "sacrieur"
    percent = await god_bonus(bot, guild_id, user_id, power if profit > 0 else "loss")
    extra = abs(profit) * percent // 100
    if extra <= 0:
        return 0, ""
    await bot.database.add_coins(guild_id, user_id, extra)
    return extra, god_line(language, god, t(language, "economy.gained", amount=coins(extra, options)))


async def settle_bet(bot, guild_id: int, user_id: int, bet: int, outcome: str, options: dict, language: str,
                     power: str = "casino", channel=None) -> str:
    """Fin d'une partie avec mise (déjà retirée) : `outcome` vaut win (mise doublée), draw (rendue)
    ou lose. Retourne la ligne à afficher sous le résultat (« Double ou rien » : bénéfice doublé).
    `power` : le dieu qui améliore ce jeu (casino : Ecaflip, rps : Iop). `channel` : pour la quête « casino »."""
    await track(bot, guild_id, user_id, "casino", 1, channel)
    extra = await double_gain(bot, guild_id, user_id, bet) if outcome == "win" else 0
    if outcome == "win":
        balance = await bot.database.add_coins(guild_id, user_id, bet * 2)
    elif outcome == "draw":
        balance = await bot.database.add_coins(guild_id, user_id, bet)
    else:
        balance = await bot.database.get_balance(guild_id, user_id)
    profit = {"win": bet, "draw": 0, "lose": -bet}[outcome]
    god_coins, god_text = await _god_extra(bot, guild_id, user_id, profit, power, options, language)
    text = t(language, f"economy.bet_{outcome}", amount=coins(bet + extra, options),
             balance=coins(balance + god_coins, options))
    quip = await failure_quip(bot, guild_id, language) if outcome == "lose" else ""
    return text + double_text(language, extra) + god_text + quip


async def pay_back(bot, guild_id: int, user_id: int, bet: int, returned: int, options: dict, language: str,
                   channel=None) -> str:
    """Fin d'une partie de casino (mise déjà retirée) : rend `returned` pièces au joueur (0 : tout perdu,
    la mise : égalité, plus : gagné, bénéfice doublé par « Double ou rien »). Retourne la ligne à afficher."""
    await track(bot, guild_id, user_id, "casino", 1, channel)
    extra = await double_gain(bot, guild_id, user_id, returned - bet)
    balance = await (bot.database.add_coins(guild_id, user_id, returned) if returned
                     else bot.database.get_balance(guild_id, user_id))
    god_coins, god_text = await _god_extra(bot, guild_id, user_id, returned - bet, "casino", options, language)
    balance += god_coins
    if returned > bet:
        text = t(language, "economy.payout_win", amount=coins(returned - bet + extra, options),
                 balance=coins(balance, options))
        return text + double_text(language, extra) + god_text
    key = "economy.bet_draw" if returned == bet else "economy.bet_lose"
    quip = await failure_quip(bot, guild_id, language) if returned < bet else ""
    return t(language, key, amount=coins(bet - returned, options), balance=coins(balance, options)) + god_text + quip
