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
SEPARATORS = (" - ", " – ", " — ", " | ")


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
    artist, song = _parts(title)
    answers = {song}

    if artist:
        answers |= {f"{artist} {song}", f"{song} {artist}"}

    normalized = {clean(answer) for answer in answers}

    return {answer for answer in normalized if answer}


def song_key(title: str) -> str:
    """Le morceau seul, nettoyé : deux vidéos du même morceau (clip, réupload...) ont la même clé."""
    return clean(_parts(title)[1])


def _parts(title: str) -> tuple[str | None, str]:
    """(artiste, morceau) sans « (Clip officiel) » ni « feat. X » : le feat est retiré de chaque
    partie séparément (« MHD feat. Tiakola - Pololo » garde bien « Pololo »)."""
    artist, song = _split(BRACKETS.sub("", title))

    return (FEAT.sub("", artist) if artist else None), FEAT.sub("", song)


def _split(title: str) -> tuple[str | None, str]:
    """(artiste, morceau) ; « Artiste - Morceau | Chaîne » : la chaîne en fin de titre est retirée."""
    for separator in SEPARATORS:
        if separator in title:
            artist, song = title.split(separator, 1)
            return artist, song.split(" | ")[0]

    return None, title


def clean(text: str) -> str:
    """Texte comparable : sans accents, ponctuation, « clip officiel », « lyrics »..."""
    return normalize(NOISE.sub(" ", normalize(text)))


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


def compact(text: str) -> str:
    """Ce qui compte pour « exact » : les lettres et chiffres, sans accents ni majuscules, ponctuation
    ni espaces (« J'suis » = « jsuis » = « j suis »)."""
    return normalize(text).replace(" ", "")


def is_exact(guess: str, puzzle) -> bool:
    """Le message est-il la ligne exacte ? (majuscules, accents, ponctuation et espaces ignorés)"""
    return bool(puzzle.answer) and compact(BRACKETS.sub(" ", guess)) == puzzle.answer
