"""Cartes à jouer dessinées : de vraies cartes (rang et couleur dans les coins, grande couleur au centre ;
dos rouge pour une carte cachée). Table du blackjack (croupier en haut, joueur en bas) et rangée du plus ou moins."""
import io

from PIL import Image, ImageDraw

from .fonts import get_font

CARD_W, CARD_H, GAP, MARGIN, LABEL = 96, 136, 12, 24, 34
FELT, FELT_EDGE, LABEL_INK = (22, 101, 52), (14, 74, 37), (220, 240, 225)
GOLD, RED, BLACK, BACK, BACK_LINE = (245, 196, 66), (200, 30, 45), (25, 25, 30), (165, 28, 48), (215, 90, 105)
RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
MIN_CARDS = 5  # largeur minimale de la table : elle ne change pas de taille aux premières cartes


def _back() -> Image.Image:
    """Dos de carte : cadre blanc, fond rouge à hachures (dessiné à part, les hachures ne débordent pas)."""
    inner = Image.new("RGB", (CARD_W - 12, CARD_H - 12), BACK)
    lines = ImageDraw.Draw(inner)
    for offset in range(-CARD_H, CARD_W, 12):
        lines.line((offset, 0, offset + CARD_H, CARD_H), fill=BACK_LINE, width=2)
    card = Image.new("RGBA", (CARD_W, CARD_H), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), 10, fill=(250, 250, 250))
    mask = Image.new("L", inner.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, inner.width - 1, inner.height - 1), 7, fill=255)
    card.paste(inner, (6, 6), mask)
    return card


def _card(image: Image.Image, draw: ImageDraw.ImageDraw, x: int, y: int, card: tuple[int, str] | None) -> None:
    box = (x, y, x + CARD_W, y + CARD_H)
    if card is None:
        back = _back()
        image.paste(back, (x, y), back)
        return

    rank, suit = RANKS[card[0] - 1], card[1]
    ink = RED if suit in "♥♦" else BLACK
    draw.rounded_rectangle(box, 10, fill=(252, 252, 250), outline=(190, 190, 190), width=2)
    corner, small, big = get_font(24, bold=True), get_font(20), get_font(54)
    draw.text((x + 9, y + 6), rank, font=corner, fill=ink)
    draw.text((x + 10, y + 32), suit, font=small, fill=ink)
    draw.text((x + CARD_W - 9, y + CARD_H - 6), rank, font=corner, fill=ink, anchor="rd")
    draw.text((x + CARD_W / 2, y + CARD_H / 2 + 6), suit, font=big, fill=ink, anchor="mm")


def blackjack_table(dealer: list, hidden: int, player: list, dealer_label: str, player_label: str) -> io.BytesIO:
    """PNG de la table. `hidden` : cartes du croupier encore face cachée (dessinées après les visibles)."""
    columns = max(MIN_CARDS, len(dealer) + hidden, len(player))
    width = MARGIN * 2 + columns * CARD_W + (columns - 1) * GAP
    height = MARGIN * 2 + 2 * (LABEL + CARD_H) + MARGIN
    image = Image.new("RGB", (width, height), FELT)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, width - 5, height - 5), 18, outline=FELT_EDGE, width=6)

    rows = ((dealer_label, list(dealer) + [None] * hidden), (player_label, list(player)))
    y = MARGIN
    for label, cards in rows:
        draw.text((MARGIN, y), label, font=get_font(22, bold=True), fill=LABEL_INK)
        for index, card in enumerate(cards):
            _card(image, draw, MARGIN + index * (CARD_W + GAP), y + LABEL, card)
        y += LABEL + CARD_H + MARGIN

    return _png(image)


def card_row(cards: list, label: str) -> io.BytesIO:
    """PNG du plus ou moins : les cartes tirées de gauche à droite, la dernière (celle en jeu) entourée d'or."""
    columns = max(MIN_CARDS, len(cards))
    width = MARGIN * 2 + columns * CARD_W + (columns - 1) * GAP
    image = Image.new("RGB", (width, MARGIN * 2 + LABEL + CARD_H), FELT)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, width - 5, image.height - 5), 18, outline=FELT_EDGE, width=6)
    draw.text((MARGIN, MARGIN), label, font=get_font(22, bold=True), fill=LABEL_INK)
    for index, card in enumerate(cards):
        x = MARGIN + index * (CARD_W + GAP)
        if index == len(cards) - 1:
            draw.rounded_rectangle((x - 5, MARGIN + LABEL - 5, x + CARD_W + 5, MARGIN + LABEL + CARD_H + 5), 13, fill=GOLD)
        _card(image, draw, x, MARGIN + LABEL, card)
    return _png(image)


def _png(image: Image.Image) -> io.BytesIO:
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    buffer.seek(0)
    return buffer
