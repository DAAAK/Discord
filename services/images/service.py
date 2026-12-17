from pathlib import Path

from PIL import ImageDraw

import discord

from .avatar import download_avatar
from .fonts import get_font
from .paths import ASSETS_PATH
from .storage import save_temp_png
from .rank_card import (
    build_background,
    paste_avatar,
    draw_status,
    draw_details,
    draw_xp_bar,
)


class ImageService:

    get_font = staticmethod(get_font)
    download_avatar = staticmethod(download_avatar)

    def __init__(self):
        self.assets_path = ASSETS_PATH

    # =====================================================
    # RANK CARD
    # =====================================================

    async def generate_rank_card(
        self,
        user: discord.User | discord.Member,
        display_name: str,
        status: discord.Status,
        level: int,
        rank: int,
        current_xp: int,
        next_level_xp: int,
    ) -> Path:

        background_path = self.assets_path / "rank.jpg"

        if not background_path.exists():
            raise FileNotFoundError(f"Image introuvable : " f"{background_path}")

        canvas, width, height = build_background(background_path)

        draw = ImageDraw.Draw(canvas)

        margin = 40
        avatar_size = 150

        base_y = height // 2 - avatar_size // 2

        # =================================================
        # AVATAR + STATUS
        # =================================================

        avatar = await self.download_avatar(user)

        avatar_x = margin
        avatar_y = base_y

        paste_avatar(canvas, draw, avatar, avatar_x, avatar_y, avatar_size)

        draw_status(draw, status, avatar_x, avatar_y, avatar_size)

        # =================================================
        # TEXT + XP BAR
        # =================================================

        text_x = avatar_x + avatar_size + 40

        name_y = base_y
        rank_y = name_y + 50
        bar_y = rank_y + 60

        username_font = self.get_font(36, bold=True)

        small_font = self.get_font(20)

        draw_details(
            draw,
            text_x,
            name_y,
            rank_y,
            display_name,
            rank,
            level,
            username_font,
            small_font,
        )

        draw_xp_bar(draw, text_x, bar_y, current_xp, next_level_xp, small_font)

        return save_temp_png(canvas, user.id)
