"""Meilleures cartes du gacha pour le site (comme /meilleures-cartes).

GET /gacha/best?guild=…&page=… → {page, lastPage, cards: [{rank, id, name, anime, image, url, rarity, owner}]}
`page` : 0 = les 10 plus populaires. `owner` : l'id du propriétaire sur ce serveur, ou null.
"""
from aiohttp import web

from bot_api.keys import BOT
from cogs.gacha.anilist import AniListUnavailable
from cogs.gacha.best import PAGE_SIZE, best_page, rarity_at
from cogs.gacha.best_command import LAST_PAGE

routes = web.RouteTableDef()


@routes.get("/gacha/best")
async def best(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    try:
        guild_id, page = int(request.query["guild"]), int(request.query.get("page", "0"))
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild et page attendus") from None
    if not 0 <= page <= LAST_PAGE:
        raise ValueError("Page invalide")
    try:
        characters = await best_page(page)
    except AniListUnavailable:
        return web.json_response({"error": "AniList ne répond pas, réessaie dans une minute"}, status=503)
    owners = await bot.database.gacha_owners(guild_id, [c.id for c in characters])
    first = page * PAGE_SIZE + 1
    cards = [{"rank": rank, "id": c.id, "name": c.name, "anime": c.anime, "image": c.image, "url": c.url,
              "rarity": rarity_at(rank).key, "owner": str(owners[c.id]) if c.id in owners else None}
             for rank, c in enumerate(characters, start=first)]
    return web.json_response({"page": page, "lastPage": LAST_PAGE, "cards": cards})
