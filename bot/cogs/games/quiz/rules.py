"""Règles du quiz perso : difficultés et points de rapidité."""

# Difficulté : parmi combien des persos les plus aimés d'AniList, et le réglage d'XP (onglet XP du site)
DIFFICULTIES = {"facile": (200, "quizXpEasy"), "normal": (1000, "quizXpNormal"), "difficile": (5000, "quizXpHard")}


def speed_points(stage: int, bonus: int = 3) -> int:
    """Plus l'image était cachée, plus ça rapporte : ×`bonus` à la 1re image, un de moins à chaque image,
    jamais moins de ×1 (`bonus` : quizSpeedBonus de l'économie ; 1 = pas de bonus)."""
    return max(1, bonus - stage)
