"""Quiz perso : le nom doit être bien écrit, aucune faute de frappe acceptée.
(Le blind test garde sa propre tolérance, plus souple : cogs/blindtest/answers.py.)

Seuls la casse, les accents et la ponctuation sont ignorés : « Light Yagami », « light-yagami »
et « yagami » sont bons ; « yagmi », « yami » ou « zenos » (pour Genos) ne le sont pas."""
from cogs.blindtest.answers import normalize


def is_right(guess: str, answers: set[str]) -> bool:
    """La réponse du joueur est-elle exactement le nom, le prénom ou le nom complet du perso ?"""
    return normalize(guess) in answers
