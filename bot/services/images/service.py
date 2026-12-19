from .leaderboard_card import generate_leaderboard_card
from .rank_card import generate_rank_card
from .wanted_card import generate_wanted_card


class ImageService:
    """Images générées par le bot (avec les robots de assets/crapule)."""

    generate_rank_card = staticmethod(generate_rank_card)
    generate_leaderboard_card = staticmethod(generate_leaderboard_card)
    generate_wanted_card = staticmethod(generate_wanted_card)
