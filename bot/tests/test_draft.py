"""/draft à l'aveugle : persos (fichier + changements du serveur), tours, passe, choix du bot, score, mises."""
import asyncio
import random
from types import SimpleNamespace

from cogs.games.draft import pool as draft_pool
from cogs.games.draft.pool import STATS, Fighter, merge
from cogs.games.draft.rules import BOT, MIN_POOL, Draft, compare, deck, winner
from cogs.games.draft.view import DraftView

from test_economy import OPTIONS, Wallets, fake_bot


def fighters(count: int, value=lambda i, key: 5) -> list[Fighter]:
    return [Fighter(i, f"Perso {i}", "Anime", None, {key: value(i, key) for key in STATS}) for i in range(1, count + 1)]


def test_starting_characters_have_every_stat_between_1_and_10():
    characters = draft_pool.default_fighters()
    assert len(characters) >= 150 and len(STATS) == 5
    assert all(1 <= f.stat(key) <= 10 for f in characters.values() for key in STATS)


def test_top_50_characters_are_mythic_and_fall_much_less_often():
    characters = draft_pool.default_fighters()
    assert characters[127691].rarity == "mythic" and characters[40].rarity == "mythic"  # Gojo, Luffy : top 50
    assert characters[137260].rarity == "legendary"  # Gabimaru : 300e
    weights = {"mythic": 1, "legendary": 6}
    pool = [Fighter(i, "M", None, None, {}, "mythic") for i in range(50)]
    pool += [Fighter(100 + i, "L", None, None, {}, "legendary") for i in range(50)]
    rng, mythics = random.Random(7), 0
    for _ in range(2000):
        mythics += sum(f.rarity == "mythic" for f in deck(pool, weights, rng)[-10:])  # 10 premiers persos tirés
    assert 0.08 < mythics / 20000 < 0.22  # environ 1 sur 7 (contre 1 sur 2 sans poids)
    assert all(f.rarity == "legendary" for f in deck(pool, {"mythic": 0, "legendary": 1}, rng)[-50:])


def test_server_changes_override_remove_or_add_characters():
    gojo = 127691
    changes = [{"id": gojo, "name": "Gojo", "anime": "JJK", "image": None, "stats": {"strength": 42}, "removed": False},
               {"id": 40, "name": "Luffy", "anime": None, "image": None, "stats": {}, "removed": True},
               {"id": 999999, "name": "Nouveau", "anime": None, "image": None, "stats": {"iq": 7}, "removed": False,
                "rarity": "common"}]
    by_id = {f.id: f for f in merge(changes)}
    assert by_id[gojo].stat("strength") == 10 and by_id[gojo].stat("speed") == 1  # bornée à 10, manquante : 1
    assert 40 not in by_id and by_id[999999].stat("iq") == 7 and by_id[999999].rarity == "common"
    assert by_id[gojo].rarity == "epic"  # rareté inconnue : Épique par défaut


def test_turns_alternate_skip_once_and_every_stat_is_filled():
    draft = Draft(fighters(MIN_POOL), [1, 2], random.Random(3))
    first = draft.current
    assert draft.player == 1 and draft.skip() and draft.current != first and not draft.skip()
    draft.place("iq")
    assert draft.player == 2 and draft.free(1) == [k for k in STATS if k != "iq"]
    draft.fill_randomly()
    assert draft.done and draft.current is None
    used = [f.id for team in draft.teams.values() for f in team.values()]
    assert len(used) == 10 and len(set(used)) == 10  # jamais deux fois le même perso


def test_most_stats_won_then_total_decides():
    strong, weak = fighters(1, lambda i, k: 9)[0], fighters(1, lambda i, k: 2)[0]
    team = lambda f: {key: f for key in STATS}
    assert winner(compare(team(strong), team(weak))) == 0 and winner(compare(team(weak), team(strong))) == 1
    assert winner(compare(team(strong), team(strong))) is None
    mixed = {**team(weak), "strength": fighters(1, lambda i, k: 10)[0], "speed": strong}  # 2 stats gagnées, total plus haut
    other = {**team(weak), "iq": fighters(1, lambda i, k: 3)[0], "abilities": fighters(1, lambda i, k: 3)[0]}
    assert winner(compare(mixed, other)) == 0


def test_bot_puts_a_character_where_it_is_best():
    genius = Fighter(1, "Génie", None, None, {"strength": 1, "speed": 1, "abilities": 1, "iq": 10, "durability": 1})
    draft = Draft(fighters(MIN_POOL) + [genius], [1, BOT], random.Random(0))
    draft.place("strength")
    draft.current = genius
    draft.play_bots()
    assert draft.teams[BOT]["iq"] == genius and draft.player == 1


def test_a_full_game_against_the_bot_pays_the_bet():
    async def scenario():
        wallets = Wallets(u1=100)  # mise de 50 déjà retirée
        bot = fake_bot(wallets)
        member = SimpleNamespace(id=1, display_name="Joueur", mention="<@1>", guild=SimpleNamespace(id=1))
        cog = SimpleNamespace(bot=bot, draft=None)
        log = []

        async def edit_message(**kwargs):
            log.append(kwargs)

        async def defer():
            pass
        click = SimpleNamespace(user=member, response=SimpleNamespace(edit_message=edit_message, defer=defer),
                                edit_original_response=edit_message, channel=None)
        view = DraftView(cog, Draft(fighters(MIN_POOL, lambda i, k: i), [1, BOT], random.Random(5)),
                         {1: member}, "fr", 50, OPTIONS)
        while not view.finished:
            await view.children[STATS.index(view.draft.free(1)[0])].callback(click)
        result = view.draft.result()
        description = log[-1]["embed"].description
        assert "résultat" in log[-1]["embed"].title and "solde" in description
        assert wallets.balances[1] == {0: 200, None: 150, 1: 100}[result]
        assert log[-1]["attachments"][0].filename == "draft.png"  # image face à face (persos sans image ici)
    asyncio.run(scenario())


def test_a_draft_counts_for_quests_played_won_and_bet(monkeypatch):
    from cogs.games.draft import ending, payout
    tracked = []

    async def track(_bot, _guild, user, action, amount=1, channel=None):
        tracked.append((user, action))
    monkeypatch.setattr(ending, "track", track)
    monkeypatch.setattr(payout, "track", track)

    async def scenario():
        bot = fake_bot(Wallets(u1=0, u2=0))
        members = {u: SimpleNamespace(id=u, display_name=str(u), mention=f"<@{u}>", guild=SimpleNamespace(id=1))
                   for u in (1, 2)}
        strong, weak = fighters(1, lambda i, k: 9)[0], fighters(1, lambda i, k: 2)[0]
        draft = Draft(fighters(MIN_POOL), [1, 2], random.Random(1))
        draft.teams = {1: {key: strong for key in STATS}, 2: {key: weak for key in STATS}}
        view = SimpleNamespace(draft=draft, language="fr", members=members, message=None, guild_id=1, bet=10,
                               options=OPTIONS, cog=SimpleNamespace(bot=bot))
        await ending.ending(view, None, False)
    asyncio.run(scenario())
    assert sorted(tracked) == [(1, "casino"), (1, "draft"), (1, "draft_win"), (1, "games"), (2, "casino"), (2, "draft")]
