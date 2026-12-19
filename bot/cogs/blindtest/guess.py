"""Ce qu'un message trouve : une seule chose, ou plusieurs d'un coup
(« naruto blue bird », « blue bird - naruto », « blue bird / naruto »…)."""
from difflib import SequenceMatcher

from .answers import SIMILARITY, is_correct, normalize
from .song import Part

EXACT_BELOW = 5  # réponse courte (« snk », « fma ») : il faut l'écrire exactement dans une phrase


def found_parts(guess: str, parts: list[Part]) -> list[Part]:
    """Les parties trouvées par ce message : le message entier, ou un morceau du message."""
    found = [part for part in parts if is_correct(guess, part.answers)]

    if len(parts) > 1 and len(found) < len(parts):
        words = normalize(guess).split()
        found += [part for part in parts if part not in found and _inside(words, part.answers)]

    return found


def _inside(words: list[str], answers: set[str]) -> bool:
    """Une réponse se trouve-t-elle quelque part dans le message (fautes de frappe tolérées) ?"""
    for answer in answers:
        size = len(answer.split())

        for length in {max(1, size - 1), size, size + 1}:
            for start in range(len(words) - length + 1):
                window = " ".join(words[start:start + length])

                if window == answer or (len(answer) >= EXACT_BELOW
                                        and SequenceMatcher(None, window, answer).ratio() >= SIMILARITY):
                    return True

    return False
