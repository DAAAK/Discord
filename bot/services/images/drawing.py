from PIL import Image, ImageDraw, ImageOps

from .fonts import get_font
from .glyphs import printable

INK = (20, 20, 22)  # noir des contours des robots
MUTED = (95, 99, 108)


def fit_text(draw: ImageDraw.ImageDraw, text: str, size: int, max_width: int, bold: bool):
    """Réduit la police (jusqu'aux 2/3), puis tronque avec « … » : un pseudo très long reste lisible.

    Les caractères que la police ne sait pas dessiner sont adaptés ou retirés (pas de carré barré)."""
    text = printable(text, bold) or "?"
    minimum = size * 2 // 3

    while size > minimum and draw.textlength(text, font=get_font(size, bold=bold)) > max_width:
        size -= 2

    font = get_font(size, bold=bold)

    return font, _truncate(draw, text, font, max_width)


def _truncate(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> str:
    while len(text) > 1 and draw.textlength(text, font=font) > max_width:
        text = text[:-2] + "…"
    return text


def wrap_text(draw: ImageDraw.ImageDraw, text: str, size: int, max_width: int, max_lines: int = 2):
    """Comme fit_text, mais une phrase trop longue passe à la ligne (max_lines lignes au plus)."""
    text, smaller = printable(text), get_font(size * 5 // 6)
    if draw.textlength(text, font=smaller) <= max_width:  # tient sur une ligne sans trop rétrécir
        font, single = fit_text(draw, text, size, max_width, bold=False)
        return font, [single]

    font, lines = smaller, [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if draw.textlength(candidate, font=font) <= max_width or not lines[-1] or len(lines) == max_lines:
            lines[-1] = candidate
        else:
            lines.append(word)

    return font, [_truncate(draw, line, font, max_width) for line in lines]


def draw_centered(draw: ImageDraw.ImageDraw, text: str, center_x: int, y: int, font, fill=INK) -> None:
    draw.text((center_x, y), text, font=font, fill=fill, anchor="mt")


def paste_circle(canvas: Image.Image, image: Image.Image | None, x: int, y: int, size: int, outline: int = 5) -> None:
    """Avatar rond avec un contour noir épais (même style que les robots). None : rond gris."""
    if image is None:
        image = Image.new("RGBA", (size, size), (200, 204, 210, 255))

    fitted = ImageOps.fit(image.convert("RGBA"), (size, size), method=Image.Resampling.LANCZOS)

    # Masque dessiné 4× plus grand puis réduit : bord du cercle lissé
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)

    canvas.paste(fitted, (x, y), mask)
    ImageDraw.Draw(canvas).ellipse((x, y, x + size - 1, y + size - 1), outline=INK, width=outline)
