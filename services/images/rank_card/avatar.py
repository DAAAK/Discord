from PIL import Image, ImageDraw, ImageOps

import discord

STATUS_COLORS = {
    discord.Status.online: (67, 181, 129),
    discord.Status.idle: (250, 166, 26),
    discord.Status.dnd: (240, 71, 71),
    discord.Status.offline: (116, 127, 141),
}


def paste_avatar(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    avatar: Image.Image,
    avatar_x: int,
    avatar_y: int,
    avatar_size: int,
) -> None:

    avatar = ImageOps.fit(
        avatar, (avatar_size, avatar_size), method=Image.Resampling.LANCZOS
    )

    mask = Image.new("L", (avatar_size, avatar_size), 0)

    mask_draw = ImageDraw.Draw(mask)

    mask_draw.ellipse((0, 0, avatar_size - 1, avatar_size - 1), fill=255)

    canvas.paste(avatar, (avatar_x, avatar_y), mask)

    # Bordure avatar
    draw.ellipse(
        (avatar_x, avatar_y, avatar_x + avatar_size, avatar_y + avatar_size),
        outline="white",
        width=4,
    )


def draw_status(
    draw: ImageDraw.ImageDraw,
    status: discord.Status,
    avatar_x: int,
    avatar_y: int,
    avatar_size: int,
) -> None:

    status_color = STATUS_COLORS.get(status, (116, 127, 141))

    dot_size = 28

    dot_x = avatar_x + avatar_size - 50

    dot_y = avatar_y + avatar_size - dot_size + 10

    draw.ellipse(
        (dot_x, dot_y, dot_x + dot_size, dot_y + dot_size),
        fill=status_color,
        outline="black",
        width=2,
    )
