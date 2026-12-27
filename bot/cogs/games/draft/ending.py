"""Fin d'un /draft : le résultat stat par stat (texte + image face à face), puis les pièces (mise ou victoire)."""
import discord

from services.quests import track

from .board import board_file
from .embeds import player_name, result_embed
from .payout import pay
from .rules import BOT


async def ending(view, channel, timed_out: bool) -> tuple[discord.Embed, discord.File | None]:
    """(embed du résultat, image jointe ou None). `view` : la DraftView terminée."""
    draft, language = view.draft, view.language
    won = draft.result()
    embed = result_embed(language, draft, view.members, won, timed_out)
    channel = view.message.channel if view.message else channel
    for index, player in enumerate(draft.players):  # quêtes : draft joué, draft gagné (et « parties gagnées »)
        if player != BOT:
            await track(view.cog.bot, view.guild_id, player, "draft", 1, channel)
            for action in ("draft_win", "games") if won == index else ():
                await track(view.cog.bot, view.guild_id, player, action, 1, channel)
    line = await pay(view.cog.bot, view.guild_id, view.members, draft.players, won, view.bet, view.options,
                     language, channel)
    embed.description += f"\n{line}" if line else ""
    names = tuple(player_name(language, view.members, player) for player in draft.players)
    board = await board_file((draft.teams[draft.players[0]], draft.teams[draft.players[1]]), names, language)
    if board is not None:
        embed.set_image(url="attachment://draft.png")
    return embed, board
