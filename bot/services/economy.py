"""Monnaie du serveur (module « economy »), utilisée aussi par les jeux, le gacha et les niveaux.
Les montants (gains, prix, mise maximale…) se règlent sur le site, onglet Économie."""
import discord

from services.double import double_gain
from services.gods import GAME_POWERS, with_bonus
from services.i18n import t


async def economy_options(bot, guild_id: int) -> dict | None:
    """Réglages de l'économie, ou None si le module n'est pas activé sur ce serveur."""
    if not await bot.guild_settings.is_enabled(guild_id, "economy"):
        return None
    return await bot.guild_settings.options(guild_id, "economy")


def coins(amount: int, options: dict) -> str:
    """« 1 250 🪙 »"""
    return f"{amount:,}".replace(",", " ") + f" {options['currencyEmoji']}"


async def reward_game(bot, member: discord.abc.User, key: str, count: float = 1,
                      percent: int = 0) -> tuple[int, dict | None]:
    """Gain d'un jeu (`key` : hangmanWin, rpsWin, quizWin, emojiWin, anagramWin, blindtestPoint), plafonné par jour.
    `percent` : % en plus (palier de collection sur l'anime d'un quiz). Retourne (pièces ajoutées, réglages) ;
    (0, None) si l'économie est désactivée."""
    guild = getattr(member, "guild", None)
    options = await economy_options(bot, guild.id) if guild else None
    amount = round(options[key] * count) if options else 0  # count : 0,5 point au blind test
    amount += amount * max(percent, 0) // 100

    if amount <= 0:
        return 0, options
    if key in GAME_POWERS:  # dieu du membre (/dieu) : Iop, Crâ, Pandawa…
        amount = await with_bonus(bot, guild.id, member.id, GAME_POWERS[key], amount)
    boost = await bot.database.get_coin_multiplier(guild.id, member.id)  # boost acheté : gain et plafond
    cap = await with_bonus(bot, guild.id, member.id, "cap", options["gameDailyCap"] * boost // 100)  # Féca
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
