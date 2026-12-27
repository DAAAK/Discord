"""Fin du /draft : mise gagnée, rendue ou perdue (contre le bot ou entre membres), sinon pièces et XP de victoire
(réglages draftWin de l'onglet Économie et draftXp de l'onglet XP). Iop (/dieu) améliore les gains, comme au chifoumi."""
from services.bets import settle_bet
from services.economy import coins, reward_game
from services.game_gain import game_gain_line
from services.i18n import t
from services.quests import track
from services.xp.games import reward_game_xp, xp_text

from .rules import BOT


async def _victory(bot, member, language: str, channel) -> str:
    """Pièces (plafonnées par jour) et XP du gagnant, sans mise."""
    gained, options = await reward_game(bot, member, "draftWin")
    won = await game_gain_line(bot, member, language, gained, options, "draftWin")
    xp = xp_text(language, await reward_game_xp(bot, member, "draftXp", channel))
    return " ".join(part for part in (won, xp) if part)


async def _duel_stakes(bot, guild_id: int, members: dict, players: list[int], winner: int | None, bet: int,
                       options: dict, language: str) -> str:
    """Entre membres : chacun a misé `bet`, le gagnant récupère tout ; égalité : chacun reprend sa mise."""
    for player in players:  # quête « parties avec mise »
        await track(bot, guild_id, player, "casino", 1)
    if winner is None:
        for player in players:
            await bot.database.add_coins(guild_id, player, bet)
        return t(language, "economy.duel_refunded", amount=coins(bet, options))
    player = players[winner]
    balance = await bot.database.add_coins(guild_id, player, bet * 2)
    return t(language, "economy.duel_won", user=members[player].mention, returned=coins(bet * 2, options),
             amount=coins(bet, options), balance=coins(balance, options))


async def pay(bot, guild_id: int, members: dict, players: list[int], winner: int | None, bet: int | None,
              options: dict | None, language: str, channel=None) -> str:
    """Ligne à ajouter sous le résultat."""
    if players[1] == BOT:
        human = players[0]
        if bet:
            outcome = "draw" if winner is None else ("win" if winner == 0 else "lose")
            return await settle_bet(bot, guild_id, human, bet, outcome, options, language, power="rps", channel=channel)
        return await _victory(bot, members[human], language, channel) if winner == 0 else ""
    if bet:
        return await _duel_stakes(bot, guild_id, members, players, winner, bet, options, language)
    return "" if winner is None else await _victory(bot, members[players[winner]], language, channel)
