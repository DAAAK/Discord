"""/collection par anime : la page résumé (ses animes) et la page d'un anime (ses persos, le trio
légendaire, qui a les autres persos de cet anime, pour proposer un échange)."""
import discord

from services.i18n import t

from .rarity import BY_KEY

SHOWN = 25  # animes sur la page résumé
OTHERS_SHOWN = 15  # persos « chez les autres »


def summary_embed(member: discord.Member, counts: list[tuple[str, int]], trios: set[str],
                  language: str, badges: dict[str, str] | None = None, titles: list[str] | None = None) -> discord.Embed:
    """`badges` : emoji du palier (et 👑) par anime ; `titles` : les titres du membre (« 🥇 Expert de One Piece »)."""
    badges = badges or {}
    embed = discord.Embed(title=t(language, "gacha.anime_summary_title", name=member.display_name), color=0xF5A524)
    embed.set_thumbnail(url=member.display_avatar.url)
    lines = [("🏆 " if anime in trios else "") + badges.get(anime, "") + t(language, "gacha.anime_summary_line", anime=anime, count=count)
             for anime, count in counts[:SHOWN]]
    if len(counts) > SHOWN:
        lines.append("…")
    embed.description = "\n".join(lines) or t(language, "gacha.collection_empty")
    if titles:
        embed.add_field(name=t(language, "tiers.titles"), value="\n".join(titles[:10])[:1024], inline=False)
    embed.set_footer(text=t(language, "gacha.anime_summary_footer", animes=len(counts)))
    return embed


def trio_text(trio: list[dict], owners: dict[int, int], member_id: int, language: str) -> str:
    """« ✅ Luffy · 🔁 Zoro (@Paul) · ⬜ Sanji (libre) »"""
    parts = []
    for character in trio:
        owner = owners.get(character["id"])
        if owner == member_id:
            parts.append(f"✅ {character['name']}")
        elif owner is not None:
            parts.append(f"🔁 {character['name']} (<@{owner}>)")
        else:
            parts.append(f"⬜ {character['name']} ({t(language, 'gacha.anime_trio_free')})")
    return " · ".join(parts)


def anime_embed(member: discord.Member, anime: str, cards: list[dict], info: dict | None,
                language: str, standing: str = "") -> discord.Embed:
    """`cards` : toutes les cartes de cet anime sur le serveur (tous les membres)."""
    embed = discord.Embed(title=t(language, "gacha.anime_title", anime=anime, name=member.display_name),
                          color=0xF5A524)
    if info and info.get("cover"):
        embed.set_thumbnail(url=info["cover"])

    mine = [card for card in cards if card["userid"] == member.id]
    others = [card for card in cards if card["userid"] != member.id]
    lines = [f"{BY_KEY[card['rarity']].emoji} **{card['name']}**" for card in mine]
    lines = lines or [t(language, "gacha.anime_none", name=member.display_name)]
    if standing:
        lines.insert(0, standing + "\n")

    owners = {card["characterid"]: card["userid"] for card in cards}
    trio = (info or {}).get("trio") or []
    lines.append("")
    none = "gacha.anime_trio_unknown" if info is None else "gacha.anime_trio_none"  # moins de 3 persos dans le gacha
    lines.append(t(language, "gacha.anime_trio", trio=trio_text(trio, owners, member.id, language)) if trio
                 else t(language, none))

    if others:
        listed = ", ".join(f"{card['name']} (<@{card['userid']}>)" for card in others[:OTHERS_SHOWN])
        lines.append(t(language, "gacha.anime_others", list=listed + (", …" if len(others) > OTHERS_SHOWN else "")))
    else:
        lines.append(t(language, "gacha.anime_others_none"))
    embed.description = "\n".join(lines)
    return embed
