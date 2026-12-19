"""Cartes à jouer du blackjack et du plus ou moins : tirées au hasard (paquet infini), affichées en texte."""
import random

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("♠", "♥", "♦", "♣")
HIDDEN = "`🂠`"

Card = tuple[int, str]  # (rang de 1 = As à 13 = Roi, couleur)


def draw() -> Card:
    return random.randint(1, 13), random.choice(SUITS)


def show(card: Card) -> str:
    """« `10♥` »"""
    return f"`{RANKS[card[0] - 1]}{card[1]}`"


def show_hand(cards: list[Card], hidden: int = 0) -> str:
    return " ".join([show(card) for card in cards] + [HIDDEN] * hidden)


def hand_value(cards: list[Card]) -> int:
    """Valeur au blackjack : figures = 10, As = 11 tant que la main ne dépasse pas 21, sinon 1."""
    total = sum(min(rank, 10) for rank, _ in cards)
    aces = sum(1 for rank, _ in cards if rank == 1)

    while aces and total + 10 <= 21:
        total, aces = total + 10, aces - 1
    return total
