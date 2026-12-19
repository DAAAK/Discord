"""Le « décor » de l'affiche : vieux papier, cadre, clous, photo sépia et tampon."""
import random

from PIL import Image, ImageDraw, ImageFilter, ImageOps

PAPER, BURNT = (236, 214, 166), (120, 74, 34)
BROWN, DARK = (92, 52, 22), (48, 26, 10)
RED = (168, 32, 28)


def aged_paper(width: int, height: int, seed: int) -> Image.Image:
    """Papier jauni : grain, taches et bords brûlés (toujours les mêmes pour un même membre)."""
    rng = random.Random(seed)
    paper = Image.new("RGB", (width, height), PAPER)

    grain = Image.effect_noise((width, height), 28).convert("RGB")
    paper = Image.blend(paper, ImageOps.colorize(grain.convert("L"), BURNT, PAPER), 0.25)

    stains = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(stains)
    for _ in range(14):
        x, y, r = rng.randint(0, width), rng.randint(0, height), rng.randint(20, 90)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=rng.randint(25, 60))
    paper.paste(BURNT, mask=stains.filter(ImageFilter.GaussianBlur(25)))

    # Bords brûlés : un cadre sombre très flou
    edges = Image.new("L", (width, height), 255)
    ImageDraw.Draw(edges).rectangle((40, 40, width - 40, height - 40), fill=0)
    paper.paste(BURNT, mask=edges.filter(ImageFilter.GaussianBlur(45)))

    return paper.convert("RGBA")


def draw_frame(draw: ImageDraw.ImageDraw, width: int, height: int) -> None:
    draw.rectangle((28, 28, width - 29, height - 29), outline=DARK, width=6)
    draw.rectangle((42, 42, width - 43, height - 43), outline=BROWN, width=2)

    for x, y in ((24, 24), (width - 24, 24), (24, height - 24), (width - 24, height - 24)):
        draw.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(70, 70, 74), outline=DARK, width=3)
        draw.ellipse((x - 5, y - 7, x + 1, y - 2), fill=(170, 170, 176))


def sepia_photo(image: Image.Image | None, size: int) -> Image.Image:
    """Photo carrée façon vieux tirage (rond gris si le membre n'a pas pu être chargé)."""
    if image is None:
        image = Image.new("RGB", (size, size), (150, 150, 150))

    gray = ImageOps.autocontrast(ImageOps.grayscale(ImageOps.fit(image.convert("RGB"), (size, size))), cutoff=2)

    return ImageOps.colorize(gray, DARK, (245, 228, 190)).convert("RGBA")


def stamp(text: str, font, angle: float) -> Image.Image:
    """Tampon rouge penché (« ENNEMI PUBLIC N°1 »), à coller par-dessus l'affiche."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    left, top, right, bottom = probe.textbbox((0, 0), text, font=font)
    width, height = right - left + 60, bottom - top + 40

    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle((4, 4, width - 5, height - 5), radius=12, outline=RED + (220,), width=6)
    draw.text((width // 2, height // 2), text, font=font, fill=RED + (220,), anchor="mm")

    return layer.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)


def bullet_holes(canvas: Image.Image, seed: int) -> None:
    """Deux ou trois impacts de balle dans les marges (le shérif a déjà essayé)."""
    rng, draw = random.Random(seed * 7), ImageDraw.Draw(canvas)
    spots = [(rng.randint(60, 150), rng.randint(300, 700)), (rng.randint(650, 740), rng.randint(300, 700)),
             (rng.randint(610, 720), rng.randint(245, 270))]

    for x, y in rng.sample(spots, rng.randint(2, 3)):
        draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill=BURNT)
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(30, 18, 8))


def gilded(canvas: Image.Image) -> Image.Image:
    """Affiche dorée (achetée à la boutique) : la même affiche en tons or, du brun profond au jaune clair."""
    gold = ImageOps.colorize(canvas.convert("L"), black="#241500", mid="#b8860b", white="#fff0a0")
    return gold.convert("RGBA")
