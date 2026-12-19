"""Est-ce que la réponse d'un joueur correspond au titre du morceau ?"""
import re
import unicodedata
from difflib import SequenceMatcher

# « (Official Video) », « [Clip officiel] », « feat. X »… ne font pas partie du titre à deviner.
BRACKETS = re.compile(r"[(\[{].*?[)\]}]")
FEAT = re.compile(r"\b(feat|ft|featuring)\b.*", re.IGNORECASE)
NOISE = re.compile(
    r"\b(official|officiel|officielle|video|clip|audio|lyrics?|paroles|music|hd|4k|remaster(ed)?|visualizer)\b"
)
SIMILARITY = 0.8  # tolère les petites fautes de frappe


def normalize(text: str) -> str:
    """Minuscules, sans accents ni ponctuation : « Été » et « ete ! » deviennent pareils."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    text = text.replace("&", " et ")
    text = re.sub(r"[^a-z0-9]+", " ", text)

    return " ".join(text.split())


def expected_answers(title: str) -> set[str]:
    """Réponses acceptées : le titre seul (sans l'artiste) et le titre complet nettoyé,
    l'artiste avant ou après le titre (« himra djorobite » comme « djorobite himra »)."""
    cleaned = FEAT.sub("", BRACKETS.sub("", title))
    answers = {cleaned}

    for separator in (" - ", " – ", " — ", " | "):
        if separator in cleaned:
            artist, song = cleaned.split(separator, 1)
            answers |= {song, f"{artist} {song}", f"{song} {artist}"}
            break

    normalized = {normalize(NOISE.sub(" ", normalize(answer))) for answer in answers}

    return {answer for answer in normalized if answer}


def is_correct(guess: str, answers: set[str]) -> bool:
    guess = normalize(guess)

    if len(guess) < 2:
        return False

    for answer in answers:
        if guess == answer or SequenceMatcher(None, guess, answer).ratio() >= SIMILARITY:
            return True

        # « around the world » pour « around the world la la la » : assez proche
        if len(guess) >= 4 and guess in answer and len(guess) >= 0.6 * len(answer):
            return True

    return False
