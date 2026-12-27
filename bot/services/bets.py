"""Fin des parties avec mise (pile ou face, dés, pierre-feuille-ciseaux contre le bot, casino) : la mise déjà
retirée est rendue, multipliée ou perdue. Bonus des dieux (/dieu) : Ecaflip ou Iop sur le bénéfice, Sacrieur
rend une partie de ce qui est perdu. Rubilax commente parfois une mise perdue.
Le message dit toujours clairement : mise × multiplicateur = pièces rendues, bénéfice (ou perte), solde à jour."""
from services.double import double_gain, double_text
from services.economy import coins
from services.gods import god_bonus, god_line
from services.i18n import t
from services.quests import track
from services.rubilax import failure_quip

RETURNED = {"win": 2, "draw": 1, "lose": 0}  # pièces rendues, en nombre de mises


async def _god_extra(bot, guild_id: int, user_id: int, profit: int, power: str, options: dict,
                     language: str) -> str:
    """Bonus de dieu sur un bénéfice, ou Sacrieur sur une perte : verse les pièces, retourne la ligne à afficher."""
    god = {"casino": "ecaflip", "rps": "iop"}[power] if profit > 0 else "sacrieur"
    percent = await god_bonus(bot, guild_id, user_id, power if profit > 0 else "loss")
    extra = abs(profit) * percent // 100
    if extra <= 0:
        return ""
    await bot.database.add_coins(guild_id, user_id, extra)
    return god_line(language, god, t(language, "economy.gained", amount=coins(extra, options)))


def multiplier_text(language: str, bet: int, returned: int) -> str:
    """75 rendues pour 50 misées → « 1,5 » (« 1.5 » en anglais)."""
    text = f"{round(returned / bet, 2):g}"
    return text.replace(".", ",") if language == "fr" else text


def result_line(language: str, bet: int, returned: int, balance: int, options: dict) -> str:
    """« 💰 Mise 50 🪙 × 1,5 = 75 🪙 rendues · bénéfice +25 🪙 (solde : 236 🪙) », égalité ou perte."""
    values = {"bet": coins(bet, options), "returned": coins(returned, options),
              "amount": coins(abs(returned - bet), options), "balance": coins(balance, options),
              "multiplier": multiplier_text(language, bet, returned)}
    if returned > bet:
        key = "economy.payout_win"
    elif returned == bet:
        key = "economy.bet_draw"
    else:
        key = "economy.payout_partial" if returned else "economy.bet_lose"
    return t(language, key, **values)


async def settle_bet(bot, guild_id: int, user_id: int, bet: int, outcome: str, options: dict, language: str,
                     power: str = "casino", channel=None) -> str:
    """Fin d'une partie avec mise (déjà retirée) : `outcome` vaut win (mise doublée), draw (rendue)
    ou lose. `power` : le dieu qui améliore ce jeu (casino : Ecaflip, rps : Iop). `channel` : pour la quête « casino »."""
    return await pay_back(bot, guild_id, user_id, bet, bet * RETURNED[outcome], options, language, channel, power)


async def pay_back(bot, guild_id: int, user_id: int, bet: int, returned: int, options: dict, language: str,
                   channel=None, power: str = "casino") -> str:
    """Fin d'une partie (mise déjà retirée) : rend `returned` pièces au joueur (0 : tout perdu, la mise :
    égalité, plus : gagné, bénéfice doublé par « Double ou rien »). Retourne la ligne à afficher sous le
    résultat, avec le solde relu à la fin (bonus compris) pour qu'il soit toujours à jour."""
    await track(bot, guild_id, user_id, "casino", 1, channel)
    extra = await double_gain(bot, guild_id, user_id, returned - bet)
    if returned:
        await bot.database.add_coins(guild_id, user_id, returned)
    god_text = await _god_extra(bot, guild_id, user_id, returned - bet, power, options, language)
    balance = await bot.database.get_balance(guild_id, user_id)
    quip = await failure_quip(bot, guild_id, language) if returned < bet else ""
    text = result_line(language, bet, returned, balance, options)
    return text + double_text(language, extra, options) + god_text + quip
