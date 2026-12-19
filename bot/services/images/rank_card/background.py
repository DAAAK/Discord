from pathlib import Path

from PIL import Image, ImageOps


def build_background(background_path: Path) -> tuple[Image.Image, int, int]:

    background = Image.open(background_path).convert("RGBA")

    width = background.width
    height = max(1, background.height - 200)

    # Equivalent ResizeMode.Crop + Center
    background = ImageOps.fit(
        background,
        (width, height),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )

    canvas = background.copy()

    # =================================================
    # OVERLAY NOIR
    # =================================================

    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))

    overlay_pixels = overlay.load()

    gradient_width = int(width * 0.75)

    for x in range(gradient_width):

        progress = x / max(1, gradient_width)

        alpha = int(140 * (1 - progress))

        for y in range(height):
            overlay_pixels[x, y] = (0, 0, 0, alpha)

    canvas = Image.alpha_composite(canvas, overlay)

    return canvas, width, height
