from functools import lru_cache

from PIL import Image

from .paths import ASSETS_PATH

ROBOTS_PATH = ASSETS_PATH / "crapule" / "robot_fond_transparent"

# Position (x, y) du bout du doigt dans chaque image d'origine, mesurée au pixel près :
# le robot est placé pour que ce point tombe exactement sur la cible.
FINGERTIPS = {
    "xp_pointe_droite_bas": (634, 639),
    "xp_pointe_gauche_bas": (16, 640),
    "leaderboard_top_droite": (852, 331),
    "leaderboard_top_gauche": (0, 333),
    "leaderboard_bottom_droite": (865, 498),
    "leaderboard_bottom_gauche": (0, 498),
}


@lru_cache(maxsize=32)
def _scaled(pose: str, height: int) -> tuple[Image.Image, int, int]:
    image = Image.open(ROBOTS_PATH / f"{pose}.png").convert("RGBA")
    scale = height / image.height
    resized = image.resize((round(image.width * scale), height), Image.Resampling.LANCZOS)
    tip_x, tip_y = FINGERTIPS[pose]

    return resized, round(tip_x * scale), round(tip_y * scale)


def paste_robot(canvas: Image.Image, pose: str, height: int, tip_x: int, tip_y: int) -> None:
    """Colle le robot `pose` (hauteur `height`) avec le bout de son doigt sur (tip_x, tip_y)."""
    image, offset_x, offset_y = _scaled(pose, height)
    canvas.paste(image, (tip_x - offset_x, tip_y - offset_y), image)
