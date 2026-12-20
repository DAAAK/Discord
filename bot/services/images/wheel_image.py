"""Roue de la fortune (/roue) : une vraie roue avec toutes ses cases, qui tourne (GIF) puis s'arrête sur le lot."""
import math
import random
from io import BytesIO

from PIL import Image, ImageDraw

from .fonts import get_font

SIZE = 400  # image carrée
RADIUS = 170
CENTER = (SIZE // 2, SIZE // 2 + 14)  # un peu plus bas : la flèche est au-dessus
SCALE = 2  # dessinée en grand puis réduite : bords lisses
FRAMES, FRAME_MS = 40, 70  # ~3 s d'animation
BACKGROUND = (43, 45, 49)
GOLD, DARK, WHITE = (241, 196, 15), (30, 30, 30), (255, 255, 255)
COLORS = [(231, 76, 60), (52, 152, 219), (46, 204, 113), (155, 89, 182),
          (230, 126, 34), (26, 188, 156), (233, 30, 99), (241, 196, 15)]
POINTER = 270  # la flèche est en haut (angles PIL : sens horaire depuis 3 h)


def _label(lines: list[str], color: tuple) -> Image.Image:
    """Texte d'une case, horizontal (il sera tourné le long du rayon)."""
    first = 26 if len(lines[0]) <= 5 else 19  # mot long (« BOUCLIER ») : plus petit pour tenir dans la case
    fonts = [get_font(first * SCALE, bold=True)] + [get_font(15 * SCALE, bold=True)] * (len(lines) - 1)
    sizes = [font.getbbox(line) for font, line in zip(fonts, lines)]
    width = max(box[2] - box[0] for box in sizes) + 8 * SCALE
    height = sum(box[3] - box[1] + 6 * SCALE for box in sizes)
    image = Image.new("RGBA", (width, height))
    draw, y = ImageDraw.Draw(image), 0
    for font, line, box in zip(fonts, lines, sizes):
        draw.text(((width - box[2] + box[0]) // 2 - box[0], y - box[1]), line, font=font, fill=color,
                  stroke_width=2 * SCALE if color == WHITE else 0, stroke_fill=DARK)
        y += box[3] - box[1] + 6 * SCALE
    return image


def _wheel(labels: list[list[str]]) -> Image.Image:
    """La roue seule (sans la flèche), case 0 à partir de 3 h dans le sens horaire."""
    size, radius = SIZE * SCALE, RADIUS * SCALE
    wheel = Image.new("RGBA", (size, size))
    draw, middle, step = ImageDraw.Draw(wheel), size // 2, 360 / len(labels)
    box = (middle - radius, middle - radius, middle + radius, middle + radius)
    for index, lines in enumerate(labels):
        color = COLORS[index % len(COLORS)]
        draw.pieslice(box, index * step, (index + 1) * step, fill=color, outline=WHITE, width=3 * SCALE)
        angle = math.radians((index + 0.5) * step)
        label = _label(lines, DARK if color == GOLD else WHITE).rotate(-math.degrees(angle), expand=True,
                                                                     resample=Image.Resampling.BICUBIC)
        x, y = middle + radius * 0.58 * math.cos(angle), middle + radius * 0.58 * math.sin(angle)
        wheel.alpha_composite(label, (round(x - label.width / 2), round(y - label.height / 2)))
    draw.ellipse(box, outline=GOLD, width=10 * SCALE)
    for light in range(len(labels) * 3):  # petites ampoules sur le bord
        angle = math.radians(light * 360 / (len(labels) * 3))
        x, y = middle + (radius - 5 * SCALE) * math.cos(angle), middle + (radius - 5 * SCALE) * math.sin(angle)
        draw.ellipse((x - 4 * SCALE, y - 4 * SCALE, x + 4 * SCALE, y + 4 * SCALE), fill=WHITE)
    hub = 30 * SCALE
    draw.ellipse((middle - hub, middle - hub, middle + hub, middle + hub), fill=GOLD, outline=WHITE, width=4 * SCALE)
    return wheel.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def _frame(wheel: Image.Image, turn: float) -> Image.Image:
    """La roue tournée de `turn` degrés (sens horaire), sur le fond, avec la flèche en haut."""
    image = Image.new("RGB", (SIZE, SIZE + 28), BACKGROUND)
    rotated = wheel.rotate(-turn, resample=Image.Resampling.BICUBIC)
    image.paste(rotated, (CENTER[0] - SIZE // 2, CENTER[1] - SIZE // 2), rotated)
    draw, x, top = ImageDraw.Draw(image), CENTER[0], CENTER[1] - RADIUS - 22
    draw.polygon([(x - 17, top), (x + 17, top), (x, top + 40)], fill=(231, 76, 60), outline=WHITE, width=3)
    return image


def final_turn(target: int, count: int) -> float:
    """Rotation (sens horaire) qui amène la case `target` sous la flèche, à un endroit un peu au hasard de la case."""
    step = 360 / count
    inside = random.uniform(0.2, 0.8) * step
    return (POINTER - target * step - inside) % 360


def wheel_gif(labels: list[list[str]], target: int) -> tuple[BytesIO, BytesIO]:
    """(animation GIF qui tourne puis s'arrête sur `target`, image PNG de la roue arrêtée).
    À lancer hors de la boucle asyncio (asyncio.to_thread) : quelques dixièmes de seconde."""
    wheel, end = _wheel(labels), final_turn(target, len(labels))
    start = random.uniform(0, 360)
    total = (end - start) % 360 + 360 * 4  # quatre tours complets puis l'arrêt
    frames = [_frame(wheel, start + total * (1 - (1 - k / (FRAMES - 1)) ** 3)) for k in range(FRAMES)]
    palette = frames[-1].quantize(colors=64)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    gif, png = BytesIO(), BytesIO()
    frames[0].save(gif, format="GIF", save_all=True, append_images=frames[1:],
                   duration=[FRAME_MS] * (FRAMES - 1) + [60_000], disposal=1)  # sans « loop » : un seul passage
    _frame(wheel, start + total).save(png, format="PNG")
    gif.seek(0)
    png.seek(0)
    return gif, png
