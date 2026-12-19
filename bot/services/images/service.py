from .leaderboard_card import generate_leaderboard_card
from .levelup_card import generate_levelup_card
from .rank_card import generate_rank_card
from .profile_card import generate_profile_card


class ImageService:
    """Images générées par le bot (avec les robots de assets/crapule)."""

    generate_rank_card = staticmethod(generate_rank_card)
    generate_leaderboard_card = staticmethod(generate_leaderboard_card)
    generate_profile_card = staticmethod(generate_profile_card)
    generate_levelup_card = staticmethod(generate_levelup_card)
