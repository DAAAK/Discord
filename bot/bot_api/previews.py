import discord
from aiohttp import web

from services.i18n import LANGUAGES
from services.images import ImageService
from services.images.welcome_card import generate_welcome_card
from utils.templates import fill_template
from bot_api.keys import BOT

routes = web.RouteTableDef()


async def _member(request: web.Request) -> discord.Member:
    """Le membre `user` du serveur `guild` (paramètres de l'URL)."""
    bot = request.app[BOT]

    try:
        guild_id, user_id = int(request.query["guild"]), int(request.query["user"])
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild et user attendus") from None

    guild = bot.get_guild(guild_id)

    if guild is None:
        raise LookupError("Le bot n'est pas sur ce serveur")

    try:
        return guild.get_member(user_id) or await guild.fetch_member(user_id)
    except discord.NotFound:
        raise LookupError("Membre introuvable sur ce serveur") from None


async def _language(request: web.Request, guild_id: int) -> str:
    wanted = request.query.get("language")

    return wanted if wanted in LANGUAGES else await request.app[BOT].guild_settings.language(guild_id)


def _png(path) -> web.Response:
    try:
        return web.Response(body=path.read_bytes(), content_type="image/png", headers={"Cache-Control": "no-store"})
    finally:
        path.unlink(missing_ok=True)


@routes.get("/preview/welcome")
async def welcome_preview(request: web.Request) -> web.Response:
    """Carte de bienvenue / départ avec la vraie photo du membre et la phrase donnée."""
    member = await _member(request)
    joining = request.query.get("joining", "1") != "0"
    phrase = request.query.get("message", "")[:200]
    # Comme sur Discord : sur l'image, {user} devient le pseudo
    message = fill_template(phrase.replace("{user}", "{name}"), member, member.guild)
    language = await _language(request, member.guild.id)

    return _png(await generate_welcome_card(member, joining, message, language))


@routes.get("/preview/rank")
async def rank_preview(request: web.Request) -> web.Response:
    member = await _member(request)
    database = request.app[BOT].database
    guild_id = member.guild.id

    xp = await database.get_user_xp(guild_id, member.id)
    level = await database.get_user_level(guild_id, member.id)
    rank = await database.get_user_rank(guild_id, member.id)
    _, current_xp, next_level_xp, _ = database.get_xp_stats(xp, level)

    path = await ImageService.generate_rank_card(
        member, member.display_name, member.status, level, rank, current_xp, next_level_xp,
        await _language(request, guild_id),
    )
    return _png(path)


@routes.get("/preview/profile")
async def profile_preview(request: web.Request) -> web.Response:
    """Carte /profile (affiche WANTED) avec la vraie photo, l'XP et le rang du membre."""
    member = await _member(request)
    database = request.app[BOT].database
    guild_id = member.guild.id

    perks = await database.get_perks(guild_id, member.id)  # crime perso, affiche dorée (boutique)
    path = await ImageService.generate_profile_card(
        member, member.display_name, guild_id,
        await database.get_user_xp(guild_id, member.id),
        await database.get_user_level(guild_id, member.id),
        await database.get_user_rank(guild_id, member.id),
        member.joined_at, await _language(request, guild_id),
        perks["crime"], perks["goldposter"],
    )
    return _png(path)
