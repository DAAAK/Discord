"""Monnaie du serveur (module « economy »), utilisée aussi par les jeux, le gacha et les niveaux.
Les montants (gains, prix, mise maximale…) se règlent sur le site, onglet Économie."""
import discord

from services.double import double_gain, double_text
from services.i18n import t


async def economy_options(bot, guild_id: int) -> dict | None:
    """Réglages de l'économie, ou None si le module n'est pas activé sur ce serveur."""
    if not await bot.guild_settings.is_enabled(guild_id, "economy"):
        return None
    return await bot.guild_settings.options(guild_id, "economy")


def coins(amount: int, options: dict) -> str:
    """« 1 250 🪙 »"""
    return f"{amount:,}".replace(",", " ") + f" {options['currencyEmoji']}"


async def reward_game(bot, member: discord.abc.User, key: str, count: int = 1) -> tuple[int, dict | None]:
    """Gain d'un jeu (`key` : hangmanWin, rpsWin, quizWin, emojiWin, anagramWin, blindtestPoint), plafonné par jour.
    Retourne (pièces ajoutées, réglages) ; (0, None) si l'économie est désactivée."""
    guild = getattr(member, "guild", None)
    options = await economy_options(bot, guild.id) if guild else None
    amount = options[key] * count if options else 0

    if amount <= 0:
        return 0, options
    boost = await bot.database.get_coin_multiplier(guild.id, member.id)  # boost acheté : gain et plafond
    cap = options["gameDailyCap"] * boost // 100
    earned = await bot.database.earn_game_coins(guild.id, member.id, amount * boost // 100, cap)
    return earned + await double_gain(bot, guild.id, member.id, earned), options  # « Double ou rien » hors plafond


async def reward_level_up(bot, member: discord.Member) -> tuple[int, dict | None]:
    """Bonus de pièces d'un passage de niveau (pas de plafond). `bot` : tout objet qui a
    .database et .guild_settings (le bot, ou le service XP)."""
    options = await economy_options(bot, member.guild.id)
    amount = options["levelUpCoins"] if options else 0

    if amount <= 0:
        return 0, options
    await bot.database.add_coins(member.guild.id, member.id, amount)
    return amount, options


def gained_text(language: str, amount: int, options: dict | None) -> str:
    """« +15 🪙 » à ajouter sous un résultat, ou rien."""
    return t(language, "economy.gained", amount=coins(amount, options)) if amount and options else ""


async def place_bet(bot, interaction: discord.Interaction, bet: int, capped: bool = True) -> dict | None:
    """Retire la mise (ou le prix, capped=False : sans la limite de mise) du joueur. Retourne les réglages,
    ou None après avoir expliqué pourquoi c'est impossible (économie désactivée, mise trop haute, pas assez)."""
    guild_id = interaction.guild_id
    language = await bot.guild_settings.language(guild_id)
    options = await economy_options(bot, guild_id)

    if options is None:
        error = t(language, "economy.disabled")
    elif capped and bet > options["maxBet"]:
        error = t(language, "economy.bet_too_high", max=coins(options["maxBet"], options))
    elif await bot.database.take_coins(guild_id, interaction.user.id, bet) is None:
        balance = await bot.database.get_balance(guild_id, interaction.user.id)
        error = t(language, "economy.not_enough", balance=coins(balance, options))
    else:
        return options

    await interaction.response.send_message(error, ephemeral=True)
    return None


async def settle_bet(bot, guild_id: int, user_id: int, bet: int, outcome: str, options: dict, language: str) -> str:
    """Fin d'une partie avec mise (déjà retirée) : `outcome` vaut win (mise doublée), draw (rendue)
    ou lose. Retourne la ligne à afficher sous le résultat (« Double ou rien » : bénéfice doublé)."""
    extra = await double_gain(bot, guild_id, user_id, bet) if outcome == "win" else 0
    if outcome == "win":
        balance = await bot.database.add_coins(guild_id, user_id, bet * 2)
    elif outcome == "draw":
        balance = await bot.database.add_coins(guild_id, user_id, bet)
    else:
        balance = await bot.database.get_balance(guild_id, user_id)
    text = t(language, f"economy.bet_{outcome}", amount=coins(bet + extra, options), balance=coins(balance, options))
    return text + double_text(language, extra)


async def pay_back(bot, guild_id: int, user_id: int, bet: int, returned: int, options: dict, language: str) -> str:
    """Fin d'une partie de casino (mise déjà retirée) : rend `returned` pièces au joueur (0 : tout perdu,
    la mise : égalité, plus : gagné, bénéfice doublé par « Double ou rien »). Retourne la ligne à afficher."""
    extra = await double_gain(bot, guild_id, user_id, returned - bet)
    balance = await (bot.database.add_coins(guild_id, user_id, returned) if returned
                     else bot.database.get_balance(guild_id, user_id))
    if returned > bet:
        text = t(language, "economy.payout_win", amount=coins(returned - bet + extra, options),
                 balance=coins(balance, options))
        return text + double_text(language, extra)
    key = "economy.bet_draw" if returned == bet else "economy.bet_lose"
    return t(language, key, amount=coins(bet - returned, options), balance=coins(balance, options))
