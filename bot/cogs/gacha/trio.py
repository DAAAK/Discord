"""Trio légendaire : réunir les 3 persos les plus populaires d'un même anime (Luffy, Zoro, Sanji) donne
un gros bonus en pièces, une fois par membre et par anime. Vérifié après chaque claim, tirage, fusion
et échange. Le trio : les 3 persos de l'anime les mieux classés parmi les 5 000 cartes du gacha (copie du
classement), l'affiche vient d'AniList ; gardés en base (le site les lit).
"""
import asyncio

import discord

from services.economy import coins, economy_options
from services.i18n import t

from .anilist import AniListUnavailable
from .anime_info import anime_of
from .best import LAST_RANK
from .tier_rewards import check_tiers

TRIO_SIZE = 3
FILL_EVERY = 600  # s : animes des cartes encore sans affiche ni trio
FILL_BATCH, FILL_PAUSE = 20, 3  # AniList : 30 requêtes par minute au plus


async def anime_info(bot, anime: str, character_id: int) -> dict | None:
    """Affiche (AniList) et trio de l'anime, gardés en base ; None si AniList ne répond pas. Le trio : les 3 persos
    de l'anime les mieux classés parmi les cartes du gacha (aucun s'il y en a moins de 3)."""
    cached = await bot.database.get_gacha_anime(anime)
    if cached is not None:
        return cached
    try:
        info = await anime_of(character_id)
    except AniListUnavailable as error:
        print(f"⚠️ Gacha : anime de {anime} indisponible ({str(error)[:80]})")
        return None
    trio = await bot.database.ranking_trio(anime)
    trio, cover = (trio if len(trio) == TRIO_SIZE else []), (info.cover if info else None)
    if await bot.database.ranking_count() < LAST_RANK:  # classement pas encore copié : trio pas sûr, pas de cache
        return {"anime": anime, "cover": cover, "trio": trio}
    await bot.database.save_gacha_anime(anime, cover, trio)  # même vide : on ne redemande pas sans fin
    return {"anime": anime, "cover": cover, "trio": trio}


def has_trio(info: dict | None, owned: set[int]) -> bool:
    trio = (info or {}).get("trio") or []
    return len(trio) == TRIO_SIZE and all(character["id"] in owned for character in trio)


async def check_trios(bot, member: discord.Member, channel) -> None:
    """Récompense les trios que le membre vient de compléter (ses animes d'au moins 3 persos)."""
    database, guild_id = bot.database, member.guild.id
    done = await database.gacha_trios(guild_id, member.id)
    for anime, count in await database.gacha_anime_counts(guild_id, member.id):
        if count < TRIO_SIZE or anime in done:
            continue
        owned = {card["characterid"] for card in await database.gacha_anime_cards(guild_id, anime)
                 if card["userid"] == member.id}
        info = await anime_info(bot, anime, min(owned))
        if has_trio(info, owned) and await database.record_gacha_trio(guild_id, member.id, anime):
            await announce_trio(bot, member, channel, anime, info)


async def announce_trio(bot, member: discord.Member, channel, anime: str, info: dict) -> None:
    language = await bot.guild_settings.language(member.guild.id)
    names = ", ".join(character["name"] for character in info["trio"])
    text = t(language, "gacha.trio_done", user=member.mention, names=names, anime=anime)
    economy = await economy_options(bot, member.guild.id)
    amount = (await bot.guild_settings.options(member.guild.id, "gacha")).get("trioCoins", 0)
    if economy and amount > 0:
        await bot.database.add_coins(member.guild.id, member.id, amount)
        text += "\n" + t(language, "gacha.trio_coins", amount=coins(amount, economy))
    if channel is not None:
        embed = discord.Embed(description=text, color=0xF1C40F)
        if info.get("cover"):
            embed.set_thumbnail(url=info["cover"])
        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions(users=[member]))


async def safe_check_trios(bot, member: discord.Member, channel) -> None:
    """Jamais bloquant : un souci ici ne doit pas gâcher un claim ou un échange. Vérifie aussi les paliers."""
    try:
        await check_trios(bot, member, channel)
    except Exception as error:
        print(f"⚠️ Gacha : vérification du trio impossible ({error})")
    try:
        await check_tiers(bot, member, channel)
    except Exception as error:
        print(f"⚠️ Gacha : vérification des paliers impossible ({error})")


async def fill_animes(bot) -> None:
    """En fond : affiche et trio des animes des cartes (pour /collection et le site), petit à petit."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            for anime, character_id in await bot.database.missing_gacha_animes(FILL_BATCH):
                await anime_info(bot, anime, character_id)
                await asyncio.sleep(FILL_PAUSE)
        except Exception as error:
            print(f"⚠️ Gacha : remplissage des animes interrompu ({error})")
        await asyncio.sleep(FILL_EVERY)
