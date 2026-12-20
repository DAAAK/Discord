"""Comparer titres et artistes malgré la décoration de YouTube : « KAARIS - VAN HALEN (Clip Officiel) »,
« Kaaris - Van Halen » (Deezer) et la chaîne « KaarisVEVO » parlent du même morceau / artiste."""
import re
import unicodedata

DECORATION = re.compile(r"[(\[].*?[)\]]")  # (Clip Officiel), [Official Video], (feat. X)…
FEATURING = re.compile(r"\s(feat|ft|featuring)\b\.?.*$", re.IGNORECASE)
NOISE = re.compile(r"\b(clip|officiel|official|video|audio|lyrics?|paroles|visualizer|hd|4k|music)\b")
CHANNEL_SUFFIX = re.compile(r"(vevo|\s*-\s*topic|\s*officiel|\s*official)$", re.IGNORECASE)


def normalize(text: str) -> str:
    """minuscules, sans accents ni ponctuation : « Arrêt du cœur » → « arret du coeur »."""
    text = unicodedata.normalize("NFKD", text.replace("œ", "oe").replace("Œ", "oe"))
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def song_key(title: str) -> str:
    """Le cœur d'un titre, pour reconnaître un morceau déjà joué : « kaaris van halen »."""
    title = FEATURING.sub("", DECORATION.sub(" ", title))
    return " ".join(NOISE.sub(" ", normalize(title)).split())


def contains_words(haystack: str, needle: str) -> bool:
    """`needle` apparaît dans `haystack` en mots entiers (« zoo » dans « kaaris zoo », pas « zoom »)."""
    return bool(needle) and f" {needle} " in f" {haystack} "


def same_song(a: str, b: str) -> bool:
    return contains_words(a, b) or contains_words(b, a)


def clean_channel(name: str) -> str:
    """« KaarisVEVO », « Kaaris - Topic » → « Kaaris »."""
    return CHANNEL_SUFFIX.sub("", name.strip()).strip()


def artist_in(artist: str, *texts: str) -> bool:
    """L'artiste est-il cité (titre, chaîne…) ? Mots entiers : « Sch » ne matche pas « schéma »."""
    name = normalize(artist)
    return any(contains_words(normalize(clean_channel(text)), name) for text in texts if text)


def guess_artist(title: str, uploader: str | None) -> str:
    """« Artiste - Titre » sur YouTube ; sinon le nom de la chaîne."""
    if " - " in title:
        return DECORATION.sub("", title.split(" - ")[0]).strip()
    return clean_channel(uploader or "")
