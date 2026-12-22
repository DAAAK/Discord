"""Meilleures cartes du gacha pour le site (comme /meilleures-cartes).

GET /gacha/best?guild=…&page=…&size=… → {page, size, lastPage, cards: [{rank, id, name, anime, image, url, rarity, owner}]}
`size` : 10 (défaut) ou 50 cartes par page ; `page` 0 = les plus populaires. `owner` : l'id du propriétaire sur ce serveur, ou null.
"""
from aiohttp import web

from bot_api.keys import BOT
from cogs.gacha.anilist import AniListUnavailable
from cogs.gacha.best import LAST_RANK, PAGE_SIZE, best_page, rarity_at
from cogs.gacha.search import character

SIZES = (PAGE_SIZE, 50)
SEARCH_LIMIT = 60

routes = web.RouteTableDef()


@routes.get("/gacha/best")
async def best(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    try:
        guild_id, page = int(request.query["guild"]), int(request.query.get("page", "0"))
        size = int(request.query.get("size", PAGE_SIZE))
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild, page et size attendus") from None
    last_page = LAST_RANK // size - 1
    if size not in SIZES or not 0 <= page <= last_page:
        raise ValueError("Page invalide")
    try:
        characters = await best_page(page, size)
    except AniListUnavailable:
        return web.json_response({"error": "AniList ne répond pas, réessaie dans une minute"}, status=503)
    owners = await bot.database.gacha_owners(guild_id, [c.id for c in characters])
    first = page * size + 1
    cards = [card(rank, c, owners) for rank, c in enumerate(characters, start=first)]
    return web.json_response({"page": page, "size": size, "lastPage": last_page, "cards": cards})


def card(rank: int, c, owners: dict[int, int]) -> dict:
    return {"rank": rank, "id": c.id, "name": c.name, "anime": c.anime, "image": c.image, "url": c.url,
            "rarity": rarity_at(rank).key, "owner": str(owners[c.id]) if c.id in owners else None}


@routes.get("/gacha/search")
async def search(request: web.Request) -> web.Response:
    bot = request.app[BOT]
    try:
        guild_id, text = int(request.query["guild"]), request.query["q"].strip()
    except (KeyError, ValueError):
        raise ValueError("Paramètres guild et q attendus") from None
    if not 2 <= len(text) <= 80:
        raise ValueError("Recherche de 2 à 80 caractères")
    rows = await bot.database.search_ranking(text, SEARCH_LIMIT)
    owners = await bot.database.gacha_owners(guild_id, [row["characterid"] for row in rows])
    return web.json_response({"loaded": await bot.database.ranking_count(), "total": LAST_RANK,
                              "cards": [card(row["rank"], character(row), owners) for row in rows]})
