class RPSUtilsMixin:

    # =====================================================
    # UTILS
    # =====================================================

    @staticmethod
    def get_name(choice: str) -> str:
        names = {
            "rock": "Pierre",
            "paper": "Papier",
            "scissors": "Ciseaux",
        }

        return names[choice]

    @staticmethod
    def get_emoji(choice: str) -> str:
        emojis = {
            "rock": "🪨",
            "paper": "📄",
            "scissors": "✂️",
        }

        return emojis[choice]

    @staticmethod
    def get_winner(
        challenger_choice: str,
        opponent_choice: str,
    ) -> str:

        if challenger_choice == opponent_choice:
            return "draw"

        challenger_wins = (
            (challenger_choice == "rock" and opponent_choice == "scissors")
            or (challenger_choice == "paper" and opponent_choice == "rock")
            or (challenger_choice == "scissors" and opponent_choice == "paper")
        )

        if challenger_wins:
            return "challenger"

        return "opponent"
