"""Messages du /draft : la partie en cours (perso révélé, équipes) et le résultat stat par stat."""
import discord

from services.i18n import t

from .pool import STATS, rarity_label, stat_label
from .rules import BOT, SKIPS, Draft, compare

COLORS = (0x3498DB, 0xE74C3C)  # bleu : premier joueur, rouge : second
MARKS = {1: "▶", -1: "◀", 0: "="}


def player_name(language: str, members: dict, player: int) -> str:
    return t(language, "draft.bot_name") if player == BOT else members[player].display_name


def _team(language: str, draft: Draft, player: int) -> str:
    team = draft.teams[player]
    return "\n".join(f"{stat_label(language, key)} : {team[key].name if key in team else '—'}" for key in STATS)


def game_embed(language: str, draft: Draft, members: dict) -> discord.Embed:
    fighter = draft.current
    embed = discord.Embed(title=t(language, "draft.title"), color=COLORS[draft.turn])
    if fighter is not None:
        anime = f" ({fighter.anime})" if fighter.anime else ""
        embed.description = t(language, "draft.turn", user=members[draft.player].mention, name=fighter.name, anime=anime,
                              rarity=rarity_label(language, fighter.rarity))
        if fighter.image:
            embed.set_image(url=fighter.image)  # en grand : on choisit en voyant le perso
    for index, player in enumerate(draft.players):
        icon = "🔵" if index == 0 else "🔴"
        embed.add_field(name=f"{icon} {player_name(language, members, player)}", value=_team(language, draft, player))
    embed.set_footer(text=t(language, "draft.rules", skips=SKIPS))
    return embed


def result_embed(language: str, draft: Draft, members: dict, winner: int | None, timed_out: bool) -> discord.Embed:
    first, second = draft.players
    rows = compare(draft.teams[first], draft.teams[second])
    lines = []
    for key, a, b in rows:
        mark = MARKS[(a > b) - (a < b)]
        lines.append(f"{stat_label(language, key)} : {draft.teams[first][key].name} **{a}** {mark} "
                     f"**{b}** {draft.teams[second][key].name}")
    wins_a, wins_b = sum(a > b for _, a, b in rows), sum(b > a for _, a, b in rows)
    names = [player_name(language, members, player) for player in draft.players]
    lines.append("\n" + t(language, "draft.score", first=names[0], second=names[1], a=wins_a, b=wins_b))
    if wins_a == wins_b and winner is not None:
        lines.append(t(language, "draft.tiebreak", a=sum(a for _, a, _ in rows), b=sum(b for _, _, b in rows)))
    if winner is None:
        lines.append(t(language, "draft.draw"))
    elif draft.players[winner] == BOT:
        lines.append(t(language, "draft.bot_won"))
    else:
        lines.append(t(language, "draft.won", user=members[draft.players[winner]].mention))
    if timed_out:
        lines.append(t(language, "draft.timeout"))
    color = discord.Color.gold() if winner is None else COLORS[winner]
    return discord.Embed(title=t(language, "draft.result_title"), description="\n".join(lines), color=color)
