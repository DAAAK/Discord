"""Cartes à jouer du blackjack et du plus ou moins : tirées au hasard (paquet infini), affichées en texte (plus ou moins) ou dessinées (blackjack, services/images/playing_cards.py)."""
import random

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("♠", "♥", "♦", "♣")

Card = tuple[int, str]  # (rang de 1 = As à 13 = Roi, couleur)


def draw() -> Card:
    return random.randint(1, 13), random.choice(SUITS)


def show(card: Card) -> str:
    """« `10♥` »"""
    return f"`{RANKS[card[0] - 1]}{card[1]}`"


def hand_value(cards: list[Card]) -> int:
    """Valeur au blackjack : figures = 10, As = 11 tant que la main ne dépasse pas 21, sinon 1."""
    total = sum(min(rank, 10) for rank, _ in cards)
    aces = sum(1 for rank, _ in cards if rank == 1)

    while aces and total + 10 <= 21:
        total, aces = total + 10, aces - 1
    return total


def hand_label(cards: list[Card]) -> str:
    """Valeur affichée : « 10 / 20 » quand un As compte 11 (il redescend à 1 si la carte suivante fait dépasser 21)."""
    value, low = hand_value(cards), sum(min(rank, 10) for rank, _ in cards)
    return f"{low} / {value}" if low < value < 21 else str(value)
