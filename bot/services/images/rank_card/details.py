from PIL import ImageDraw, ImageFont

BAR_WIDTH = 500
BAR_HEIGHT = 28


def draw_details(
    draw: ImageDraw.ImageDraw,
    text_x: int,
    name_y: int,
    rank_y: int,
    display_name: str,
    rank: int,
    level: int,
    username_font: ImageFont.FreeTypeFont,
    small_font: ImageFont.FreeTypeFont,
) -> None:

    safe_display_name = (
        display_name[:20] + "..." if len(display_name) > 20 else display_name
    )

    # Nom
    draw.text((text_x, name_y), safe_display_name, font=username_font, fill="white")

    # Rank
    draw.text((text_x, rank_y), f"RANK #{rank}", font=small_font, fill="white")

    # Level
    draw.text(
        (text_x + 250, rank_y),
        f"LEVEL {level}",
        font=small_font,
        fill=(255, 80, 80),
    )


def draw_xp_bar(
    draw: ImageDraw.ImageDraw,
    text_x: int,
    bar_y: int,
    current_xp: int,
    next_level_xp: int,
    small_font: ImageFont.FreeTypeFont,
) -> None:

    bar_width = BAR_WIDTH
    bar_height = BAR_HEIGHT

    percent = current_xp / next_level_xp if next_level_xp > 0 else 0

    percent = max(0, min(percent, 1))

    filled_width = int(bar_width * percent)

    # Ombre
    draw.rounded_rectangle(
        (text_x + 2, bar_y + 2, text_x + bar_width + 2, bar_y + bar_height + 2),
        radius=bar_height // 2,
        fill=(0, 0, 0, 100),
    )

    # Fond
    draw.rounded_rectangle(
        (text_x, bar_y, text_x + bar_width, bar_y + bar_height),
        radius=bar_height // 2,
        fill=(60, 60, 60),
        outline="black",
        width=2,
    )

    # Progression
    if filled_width > 0:

        draw.rounded_rectangle(
            (text_x, bar_y, text_x + filled_width, bar_y + bar_height),
            radius=bar_height // 2,
            fill=(144, 238, 144),
        )

    # XP
    draw.text(
        (text_x, bar_y + 32),
        (f"{current_xp:,} / " f"{next_level_xp:,} XP"),
        font=small_font,
        fill="white",
    )
