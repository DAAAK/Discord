"""Varier d'une partie à l'autre : les morceaux de catalogue (Disney, anime, cartoons) déjà joués sur le
serveur passent après ceux qu'on n'a pas encore entendus, les plus anciens d'abord.
En mémoire : repart de zéro au redémarrage du bot."""
from .song import Song

KEEP = 300  # morceaux retenus par serveur (plus que la taille d'un catalogue)
_heard: dict[int, list[str]] = {}


def _key(song: Song) -> str:
    return f"{song.kind}:{song.work}:{song.title}"


def fresh_first(guild_id: int, songs: list[Song]) -> list[Song]:
    """Jamais entendus d'abord (dans l'ordre mélangé reçu), puis les déjà joués, du plus ancien au plus récent."""
    heard = _heard.get(guild_id, [])
    order = {key: index for index, key in enumerate(heard)}
    new = [song for song in songs if _key(song) not in order]
    old = sorted((song for song in songs if _key(song) in order), key=lambda song: order[_key(song)])
    return new + old


def remember(guild_id: int, song: Song) -> None:
    """Un morceau de catalogue vient d'être joué sur ce serveur."""
    if song.kind is None:
        return
    heard = _heard.setdefault(guild_id, [])
    if (key := _key(song)) in heard:
        heard.remove(key)
    heard.append(key)
    del heard[:-KEEP]
