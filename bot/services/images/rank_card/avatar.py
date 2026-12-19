from PIL import ImageDraw

import discord

from ..drawing import INK

STATUS_COLORS = {
    discord.Status.online: (67, 181, 129),
    discord.Status.idle: (250, 166, 26),
    discord.Status.dnd: (240, 71, 71),
    discord.Status.offline: (116, 127, 141),
}


def draw_status(draw: ImageDraw.ImageDraw, status: discord.Status, avatar_x: int, avatar_y: int, avatar_size: int) -> None:
    """Pastille de statut (en ligne, absent...) en bas à droite de l'avatar, sur le bord du cercle."""
    color = STATUS_COLORS.get(status, STATUS_COLORS[discord.Status.offline])
    dot = avatar_size // 5
    radius = avatar_size / 2
    center_x = avatar_x + radius + radius * 0.707
    center_y = avatar_y + radius + radius * 0.707

    draw.ellipse(
        (center_x - dot / 2, center_y - dot / 2, center_x + dot / 2, center_y + dot / 2),
        fill=color, outline=INK, width=4,
    )
