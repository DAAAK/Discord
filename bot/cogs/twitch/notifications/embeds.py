import discord


def build_live_embed(
    twitch_username: str,
    stream: dict,
    mention: str,
) -> discord.Embed:

    title = stream.get("title") or "Live Twitch"

    game_name = stream.get("game_name") or "Aucun jeu"

    viewer_count = stream.get("viewer_count", 0)

    thumbnail_url = (
        stream.get("thumbnail_url", "")
        .replace("{width}", "1280")
        .replace("{height}", "720")
    )

    embed = discord.Embed(
        title=(f"🟣 {twitch_username} " f"est en LIVE !"),
        description=title,
        color=discord.Color.purple(),
        url=("https://www.twitch.tv/" f"{twitch_username}"),
    )

    embed.add_field(
        name="🎮 Jeu",
        value=game_name,
        inline=True,
    )

    embed.add_field(
        name="👀 Viewers",
        value=str(viewer_count),
        inline=True,
    )

    embed.add_field(
        name="Discord",
        value=mention,
        inline=True,
    )

    if thumbnail_url:

        # Anti-cache Twitch
        separator = "&" if "?" in thumbnail_url else "?"

        embed.set_image(
            url=(
                f"{thumbnail_url}"
                f"{separator}"
                f"cache={discord.utils.utcnow().timestamp()}"
            )
        )

    embed.set_footer(text="Twitch • K.R.O.T.E")

    return embed
