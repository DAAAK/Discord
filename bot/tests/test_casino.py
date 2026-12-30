"""Blackjack, machine à sous, plus ou moins et devinettes (sans base : faux portefeuille de test_economy)."""
import asyncio
import random
from itertools import product
from types import SimpleNamespace

from cogs.blindtest.answers import normalize
from cogs.games.casino import slots
from cogs.games.casino.blackjack_view import BlackjackView
from cogs.games.casino.cards import draw, hand_label, hand_value
from cogs.games.casino.higherlower_view import HigherLowerView, odds
from cogs.games.cog import GamesCog
from cogs.games.quiz.command import speed_points
from cogs.games.quiz.fuzzy import is_right
from cogs.games.quiz.obscure import stage_at
from cogs.games.quiz.picture import full_name_answers
from cogs.games.words.anagram import scramble
from cogs.games.words.emoji_list import ANIMES
from cogs.games.words.emoji_quiz import pick_anime
from cogs.games.words.rounds import hint
from services.bets import pay_back

from test_economy import OPTIONS, Wallets, fake_bot


def player(user_id, log):
    """Fausse interaction : la commande et les clics sur les boutons."""
    async def send_message(*args, **kwargs):
        log.append(("send", kwargs))

    async def edit_message(**kwargs):
        log.append(("edit", kwargs))

    async def edit_original_response(**kwargs):
        log.append(("edit", kwargs))

    async def original_response():
        return None
    return SimpleNamespace(user=SimpleNamespace(id=user_id, mention=f"<@{user_id}>"), guild_id=1,
                           response=SimpleNamespace(send_message=send_message, edit_message=edit_message),
                           original_response=original_response, edit_original_response=edit_original_response)


def test_card_values_and_payouts():
    assert hand_value([(1, "♠"), (13, "♥")]) == 21 and hand_value([(1, "♠"), (1, "♥"), (9, "♦")]) == 21
    assert hand_value([(10, "♠"), (12, "♥"), (5, "♦")]) == 25
    assert hand_label([(1, "♦"), (9, "♠")]) == "10 / 20" and hand_label([(1, "♦"), (9, "♠"), (5, "♥")]) == "15"
    assert hand_label([(1, "♠"), (13, "♥")]) == "21" and hand_label([(10, "♠"), (7, "♥")]) == "17"

    async def scenario():
        wallets = Wallets(u1=0)
        bot = fake_bot(wallets)
        assert "+50" in await pay_back(bot, 1, 1, 100, 150, OPTIONS, "fr") and wallets.balances[1] == 150
        assert "rendue" in await pay_back(bot, 1, 1, 100, 100, OPTIONS, "fr") and wallets.balances[1] == 250
        assert "-100" in await pay_back(bot, 1, 1, 100, 0, OPTIONS, "fr") and wallets.balances[1] == 250
    asyncio.run(scenario())


def test_result_line_says_bet_multiplier_returned_profit_and_new_balance():
    """Cas signalé : 50 misées, une paire ×1,5 → 75 rendus (mise comprise), bénéfice +25, solde 211 → 236."""
    async def scenario():
        wallets = Wallets(u1=161)  # 211 avant la partie, mise de 50 déjà retirée
        bot = fake_bot(wallets)
        coin = OPTIONS["currencyEmoji"]
        line = await pay_back(bot, 1, 1, 50, 75, OPTIONS, "fr")
        assert line.startswith(f"💰 Mise 50 {coin} × 1,5 = **75 {coin}** rendus · bénéfice **+25 {coin}**")
        assert f"(solde : 236 {coin})" in line and wallets.balances[1] == 236
        assert "× 0,5 = **25" in await pay_back(bot, 1, 1, 50, 25, OPTIONS, "fr")  # en partie rendue : perte -25
        assert "Bet 50" in await pay_back(bot, 1, 1, 50, 100, OPTIONS, "en")
    asyncio.run(scenario())


def test_slots_keep_a_small_edge_for_the_bot():
    total = sum(weight for _, weight, _ in slots.SYMBOLS)
    weights = {symbol: weight / total for symbol, weight, _ in slots.SYMBOLS}
    rtp = sum(weights[a] * weights[b] * weights[c] * slots.multiplier([a, b, c], OPTIONS)
              for a, b, c in product(weights, repeat=3))
    assert 0.85 < rtp < 0.95  # le joueur récupère ~89 % des mises sur la durée
    assert slots.multiplier(["💎"] * 3, OPTIONS) == 50 and slots.multiplier(["🍥", "🍥", "🐉"], OPTIONS) == 1.5
    assert slots.multiplier(["🍥", "🍙", "🐉"], OPTIONS) == 0
    assert slots.multiplier(["💎"] * 3, {**OPTIONS, "slotsJackpot": 100}) == 100  # réglé sur le site


def test_slots_pay_what_the_reels_show(monkeypatch):
    monkeypatch.setattr(slots, "FRAME_SECONDS", 0)

    async def scenario():
        for seed in range(30):
            random.seed(seed)
            wallets, log = Wallets(u1=100), []
            cog = GamesCog(fake_bot(wallets))
            await cog.slots.callback(cog, player(1, log), mise=10)
            line = log[-1][1]["embed"].description.split("\n")[0]
            reels = [reel.strip() for reel in line.split("**|**")[1:4]]
            assert wallets.balances[1] == 90 + int(10 * slots.multiplier(reels, OPTIONS))
            assert log[-1][1]["view"] is not None  # bouton Rejouer
    asyncio.run(scenario())


def test_blackjack_double_and_results():
    async def scenario():
        wallets, log = Wallets(u1=100), []  # mise de 50 déjà retirée
        cog = GamesCog(fake_bot(wallets))
        view = BlackjackView(cog, player(1, log), 50, OPTIONS, "fr")
        view.hand, view.dealer = [(5, "♠"), (6, "♥")], [(10, "♣"), (7, "♦")]
        random.seed(1)
        await view.double(player(1, log))
        assert view.bet == 100 and view.done and len(view.hand) == 3
        key, returned = view.outcome()
        assert wallets.balances[1] == 50 + returned  # 100 - 50 (le double) + ce qui est rendu
        assert returned == {"games.bj_win": 200, "games.bj_dealer_bust": 200, "games.bj_push": 100}.get(key, 0)

        view = BlackjackView(cog, player(1, log), 40, OPTIONS, "fr")
        view.hand, view.dealer = [(1, "♠"), (13, "♥")], [(10, "♣"), (7, "♦")]
        assert view.outcome() == ("games.bj_blackjack", 100)  # blackjackBonus : 250 %
        view.options = {**OPTIONS, "blackjackBonus": 300}
        assert view.outcome() == ("games.bj_blackjack", 120)
        view.hand = [(10, "♠"), (9, "♥"), (5, "♦")]
        assert view.outcome() == ("games.bj_bust", 0)
        assert not await view.interaction_check(player(2, log))  # pas sa partie
    asyncio.run(scenario())


def test_higherlower_multiplies_then_cash_out_or_lose():
    assert odds(13, True) is None and odds(1, False) is None and odds(7, True, edge=0) == 2
    assert round(odds(7, True), 2) == 1.90 and round(odds(2, True), 2) == round(0.95 * 12 / 11, 2)

    async def scenario():
        wallets, log = Wallets(u1=0), []
        cog = GamesCog(fake_bot(wallets))
        view = HigherLowerView(cog, player(1, log), 100, OPTIONS, "fr")
        view.cards = [(2, "♠")]
        random.seed(3)
        while not view.done and len(view.cards) < 3:
            await view.guess(True, player(1, log))
        if view.done:  # perdu : rien n'est rendu
            assert wallets.balances[1] == 0
        else:
            gain = view.gain
            await view.cash_out(player(1, log))
            assert wallets.balances[1] == gain > 100
    asyncio.run(scenario())


def test_guessing_games_want_the_exact_answer():
    assert speed_points(stage_at(3)) == 3 and speed_points(stage_at(15)) == 2 and speed_points(stage_at(99)) == 1
    assert speed_points(0, 1) == 1 and speed_points(2, 5) == 3  # quizSpeedBonus : 1 = sans bonus
    assert hint("ONE PIECE") == "O _ _   P _ _ _ _"
    assert sorted(normalize(scramble("Monkey D. Luffy")).split()[2]) == sorted("luffy")
    yui = full_name_answers("Yui Hirasawa")  # anagramme : le nom complet, dans l'ordre affiché
    assert is_right("Yui Hirasawa", yui) and not is_right("hirasawa yui", yui) and not is_right("yui", yui)
    luffy = full_name_answers("Monkey D. Luffy")
    assert is_right("monkey d luffy", luffy) and is_right("Monkey Luffy", luffy) and not is_right("luffy", luffy)
    assert len({anime.title for anime in ANIMES}) == len(ANIMES)

    class History:  # faux historique du /quiz-emoji
        async def emoji_quiz_history(self, _guild):
            return []

        async def record_emoji_quiz(self, *_args):
            pass

    emojis, title, answers = asyncio.run(pick_anime(History(), 1))
    assert emojis and is_right(title, answers) and is_right(title.upper() + " !", answers)
    assert not is_right(title[:-1], answers)  # une lettre en moins : faux, comme au quiz perso
    titans = next(a.answers for a in ANIMES if a.title == "L'Attaque des Titans")
    answers = {normalize(answer) for answer in ("L'Attaque des Titans", *titans)}
    assert is_right("snk", answers) and is_right("l'attaque des titans", answers) and not is_right("titans", answers)


def test_game_xp_follows_the_settings_and_the_daily_cap():
    from services.xp.games import reward_game_xp

    async def scenario():
        wallets = Wallets(u1=0)
        bot = fake_bot(wallets)
        member = SimpleNamespace(id=1, display_name="u1", guild=SimpleNamespace(id=1))
        settings = {"hangmanXp": 20, "quizXpHard": 80, "gameXpDailyCap": 100}

        async def options(_guild, _module):
            return settings
        bot.guild_settings.options = options
        assert await reward_game_xp(bot, member, "hangmanXp", None) == 20
        assert await reward_game_xp(bot, member, "quizXpHard", None, count=3) == 100  # 240 plafonnés à 100
        settings["hangmanXp"] = 0
        assert await reward_game_xp(bot, member, "hangmanXp", None) == 0 and wallets.xp == {1: 120}
        assert await reward_game_xp(bot, SimpleNamespace(id=2), "quizXpHard", None) == 0  # hors serveur
    asyncio.run(scenario())


def test_blackjack_shows_real_cards_with_the_dealer_card_hidden():
    from PIL import Image

    async def scenario():
        log = []
        view = BlackjackView(GamesCog(fake_bot(Wallets(u1=100))), player(1, log), 50, OPTIONS, "fr")
        view.hand, view.dealer = [(5, "♠"), (6, "♥")], [(10, "♣"), (7, "♦")]
        assert view.embed().image.url == "attachment://blackjack.png"
        hidden = Image.open(view.files()[0].fp)
        view.done = True
        shown = Image.open(view.files()[0].fp)
        assert hidden.size == shown.size and hidden.tobytes() != shown.tobytes()  # la carte cachée est retournée
        view.hand += [draw() for _ in range(5)]  # 7 cartes : la table s'élargit
        assert Image.open(view.files()[0].fp).width > shown.width
    asyncio.run(scenario())


def test_a_dealer_blackjack_is_shown_at_once(monkeypatch):
    """Comme au casino : le croupier regarde sa carte cachée, la main est perdue sans avoir à jouer."""
    from cogs.games.casino import blackjack_view

    async def scenario():
        wallets, log = Wallets(u1=100), []
        cog = GamesCog(fake_bot(wallets))
        cards = iter([(10, "♥"), (7, "♠"), (12, "♠"), (1, "♥")])  # toi : 10 + 7 ; croupier : Dame + As
        monkeypatch.setattr(blackjack_view, "draw", lambda: next(cards))
        await cog.blackjack.callback(cog, player(1, log), 10)
        view = log[0][1]["view"]
        assert view.done and view.outcome()[0] == "games.bj_lose" and wallets.balances[1] == 90
    asyncio.run(scenario())


def test_higherlower_shows_real_cards():
    from PIL import Image

    view = HigherLowerView(GamesCog(fake_bot(Wallets(u1=0))), player(1, []), 100, OPTIONS, "fr")
    assert view.embed().image.url == "attachment://higherlower.png"
    first = Image.open(view.files()[0].fp)
    view.cards += [draw() for _ in range(12)]  # longue série : seules les dernières cartes sont dessinées
    assert Image.open(view.files()[0].fp).width > first.width and "Carte" not in view.embed().description
