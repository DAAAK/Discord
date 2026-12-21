"""Marché du gacha depuis le site (qui a vérifié la connexion et l'appartenance au serveur).

POST /gacha/sell   {guild, user, character, price} → annonce la vente (bouton Acheter) dans le salon gacha
POST /gacha/cancel {guild, user, character}
POST /gacha/buy    {guild, user, character, price} → annonce l'achat dans le salon gacha
Les refus reviennent en 400 avec le message à afficher.
"""
import discord
from aiohttp import web

from bot_api.clips import _member
from bot_api.keys import BOT
from cogs.gacha.market_core import NO_PING, BuyButton, buy, sale_embed
from services.economy import economy_options
from services.i18n import t

routes = web.RouteTableDef()


async def _body(request: web.Request) -> tuple:
    bot = request.app[BOT]
    try:
        body = await request.json()
        character, price = int(body["character"]), int(body.get("price") or 0)
    except (KeyError, ValueError, TypeError):
        raise ValueError("Paramètres guild, user et character attendus") from None
    guild, member = await _member(bot, body)
    if not await bot.guild_settings.is_enabled(guild.id, "gacha"):
        raise ValueError("Le module Gacha est désactivé sur ce serveur")
    return bot, guild, member, character, price


async def _gacha_channel(bot, guild: discord.Guild):
    channel = guild.get_channel(await bot.guild_settings.channel_for(guild.id, "gacha") or 0)
    return channel if isinstance(channel, discord.abc.Messageable) else None


@routes.post("/gacha/sell")
async def sell(request: web.Request) -> web.Response:
    bot, guild, member, character, price = await _body(request)
    language = await bot.guild_settings.language(guild.id)
    economy = await economy_options(bot, guild.id)
    if economy is None:
        raise ValueError(t(language, "economy.disabled"))
    if not 1 <= price <= 1_000_000_000:
        raise ValueError("Prix invalide")
    if not await bot.database.sell_gacha_card(guild.id, member.id, character, price):
        raise ValueError(t(language, "market.not_yours"))

    channel = await _gacha_channel(bot, guild)
    if channel is not None:
        card = next(s for s in await bot.database.gacha_market(guild.id, seller_id=member.id)
                    if s["characterid"] == character)
        try:
            await channel.send(embed=sale_embed(card, price, member.id, economy, language),
                               view=BuyButton.view(character, price), allowed_mentions=NO_PING)
        except discord.HTTPException:
            pass  # la vente est faite, seule l'annonce manque
    return web.json_response({"ok": True})


@routes.post("/gacha/cancel")
async def cancel(request: web.Request) -> web.Response:
    bot, guild, member, character, _price = await _body(request)
    if not await bot.database.cancel_gacha_sale(guild.id, member.id, character):
        raise ValueError(t(await bot.guild_settings.language(guild.id), "market.not_listed"))
    return web.json_response({"ok": True})


@routes.post("/gacha/buy")
async def purchase(request: web.Request) -> web.Response:
    bot, guild, member, character, price = await _body(request)
    ok, text = await buy(bot, guild, member, character, price or None, await _gacha_channel(bot, guild))
    if not ok:
        raise ValueError(text)
    return web.json_response({"ok": True})
