"""Copie en base du classement AniList des 5 000 cartes du gacha, pour /chercher-carte et la recherche du site.

AniList ne dit pas à quel rang est un perso : on recopie donc le classement par blocs de 50 (une requête par
bloc, une toutes les 4 s pour laisser de la place aux tirages), puis on le rafraîchit une fois par jour. Après chaque mise à jour, les cartes possédées reprennent l'anime
de la copie (sync_card_animes : corrige les cartes tirées avec un ancien anime, comme un caméo).
"""
import asyncio

from .anilist import AniListUnavailable
from .best import LAST_RANK, best_page
from .franchises import regroup_animes

BLOCK = 50
MAX_AGE_HOURS = 24
PAUSE = 4  # s entre deux requêtes : AniList accepte 30 requêtes par minute au plus
CHECK_EVERY = 3600  # s


async def fill_ranking(bot) -> None:
    """Tourne tant que le bot tourne : recharge les blocs manquants ou vieux de plus d'un jour. Au démarrage,
    regroupe d'abord en base les animes en plusieurs parties (franchises.py)."""
    try:
        if renamed := await regroup_animes(bot):
            print(f"🔁 Gacha : {renamed} carte(s) regroupée(s) sous le nom de leur série")
    except Exception as error:  # base indisponible : le rechargement quotidien s'en chargera
        print(f"⚠️ Gacha : regroupement des animes impossible ({str(error)[:80]})")
    while True:
        try:
            await refresh_ranking(bot)
        except asyncio.CancelledError:
            raise
        except Exception as error:  # base indisponible un moment… on réessaie plus tard
            print(f"⚠️ Gacha : classement non mis à jour ({str(error)[:80]})")
        await asyncio.sleep(CHECK_EVERY)


async def refresh_ranking(bot, pause: float = PAUSE) -> int:
    """Recharge les blocs à refaire ; renvoie combien ont été enregistrés."""
    saved = 0
    for page in await bot.database.stale_ranking_pages(BLOCK, LAST_RANK, MAX_AGE_HOURS):
        try:
            characters = await best_page(page, BLOCK)
        except AniListUnavailable as error:
            print(f"⚠️ Gacha : bloc {page} du classement indisponible ({str(error)[:80]})")
            await asyncio.sleep(pause * 5)
            continue
        await bot.database.save_ranking(page * BLOCK + 1, characters)
        saved += 1
        await asyncio.sleep(pause)
    if saved and (fixed := await bot.database.sync_card_animes()):
        print(f"🔁 Gacha : anime corrigé sur {fixed} carte(s) possédée(s)")
    if await bot.database.ranking_count() >= LAST_RANK and (fixed := await bot.database.sync_anime_trios()):
        print(f"🔁 Gacha : trio refait pour {fixed} anime(s)")  # seulement avec des persos du gacha
    return saved
