"""Règles du /draft à l'aveugle : chaque joueur reçoit des persos un par un et place chacun sur une stat encore
libre, sans voir ses stats ni savoir qui viendra ensuite (une seule « passe » par partie). Quand les deux équipes
sont complètes, on compare stat par stat : celui qui gagne le plus de stats l'emporte (égalité : total des stats)."""
import random

from .pool import STATS, Fighter

SKIPS = 1  # persos qu'on peut passer par partie
BOT = 0  # « joueur » K.R.O.T.E dans une partie contre le bot
MIN_POOL = 2 * (len(STATS) + SKIPS)  # assez de persos pour deux équipes, passes comprises


class Draft:

    def __init__(self, pool: list[Fighter], players: list[int], rng=random, weights: dict[str, float] | None = None):
        self.deck, self.rng, self.players = deck(pool, weights or {}, rng), rng, players
        self.averages = {key: sum(f.stat(key) for f in pool) / max(len(pool), 1) for key in STATS}
        self.teams: dict[int, dict[str, Fighter]] = {player: {} for player in players}
        self.skips = {player: SKIPS for player in players}
        self.turn = 0
        self.current: Fighter | None = self.deck.pop()

    @property
    def player(self) -> int:
        return self.players[self.turn]

    @property
    def done(self) -> bool:
        return all(len(team) == len(STATS) for team in self.teams.values())

    def free(self, player: int) -> list[str]:
        return [key for key in STATS if key not in self.teams[player]]

    def place(self, stat: str) -> None:
        """Le joueur dont c'est le tour met le perso révélé sur `stat` (définitif), puis on passe au suivant."""
        if self.current is None or stat not in self.free(self.player):
            raise ValueError(stat)
        self.teams[self.player][stat] = self.current
        if self.done:
            self.current = None
            return
        for _ in self.players:  # au tour de l'autre, s'il lui reste une stat libre
            self.turn = (self.turn + 1) % len(self.players)
            if self.free(self.player):
                break
        self.current = self.deck.pop()

    def skip(self) -> bool:
        """Passe le perso révélé (une fois par partie) : un autre est tiré à la place."""
        if self.current is None or self.skips[self.player] <= 0 or not self.deck:
            return False
        self.skips[self.player] -= 1
        self.current = self.deck.pop()
        return True

    def bot_stat(self) -> str:
        """Choix du bot : la stat libre où ce perso dépasse le plus la moyenne (avec une marge d'erreur)."""
        fighter = self.current
        return max(self.free(self.player),
                   key=lambda key: fighter.stat(key) - self.averages[key] + self.rng.uniform(-2, 2))

    def play_bots(self) -> None:
        while not self.done and self.player == BOT:
            self.place(self.bot_stat())

    def result(self) -> int | None:
        """Index du gagnant dans `players` (0 ou 1), None : égalité parfaite."""
        first, second = self.players
        return winner(compare(self.teams[first], self.teams[second]))

    def fill_randomly(self) -> None:
        """Partie abandonnée (plus de clic) : les stats restantes reçoivent les persos suivants, au hasard."""
        while not self.done:
            self.place(self.rng.choice(self.free(self.player)))


def deck(pool: list[Fighter], weights: dict[str, float], rng=random) -> list[Fighter]:
    """Pioche mélangée selon la rareté (tirage pondéré sans remise) : le dernier sort en premier. Un perso de poids 6
    sort 6 fois plus souvent qu'un perso de poids 1 ; poids 0 = il ne sort qu'une fois tous les autres tirés."""
    def key(fighter: Fighter) -> float:
        weight = weights.get(fighter.rarity, 1)
        return rng.random() ** (1 / weight) if weight > 0 else -rng.random()
    return sorted(pool, key=key)


def compare(team_a: dict[str, Fighter], team_b: dict[str, Fighter]) -> list[tuple[str, int, int]]:
    """(stat, valeur de A, valeur de B) pour chaque stat."""
    return [(key, team_a[key].stat(key), team_b[key].stat(key)) for key in STATS]


def winner(rows: list[tuple[str, int, int]]) -> int | None:
    """0 : le premier joueur gagne, 1 : le second, None : égalité parfaite. Plus de stats gagnées, sinon total."""
    wins_a, wins_b = sum(a > b for _, a, b in rows), sum(b > a for _, a, b in rows)
    if wins_a == wins_b:
        wins_a, wins_b = sum(a for _, a, _ in rows), sum(b for _, _, b in rows)
    return None if wins_a == wins_b else (0 if wins_a > wins_b else 1)
