"""Paliers de collection par anime : seuils, bonus, priorité du n°1, affinité, fusion favorite, prime une seule fois."""
import asyncio
import random
from types import SimpleNamespace

from cogs.gacha import claim_rules, tier_rewards
from cogs.gacha.affinity import affinity_pick
from cogs.gacha.fusion_rules import favorite
from cogs.gacha.rarity import BY_KEY
from cogs.gacha.tiers import TIERS, anime_holder, bonus, option_key, tier_for, title
from cogs.games.words.rounds import quiz_bonus
from services.permissions.catalog import default_options
from test_economy import Wallets, fake_bot

GACHA = default_options("gacha", "fr")
ROW = {"characterid": 99, "name": "Nami", "anime": "ONE PIECE", "image": None, "url": None, "rank": 900}


class Collection(Wallets):
    """Le membre 1 a `count` persos de ONE PIECE ; le membre 2 en a 1."""

    def __init__(self, count):
        super().__init__()
        self.count, self.reached, self.gifts = count, set(), []

    async def gacha_anime_counts(self, _guild, user):
        return [("ONE PIECE", self.count if user == 1 else 1)]

    async def gacha_anime_count(self, _guild, user, _anime):
        return self.count if user == 1 else 1

    async def gacha_anime_collectors(self, _guild, _anime, _limit=10):
        return [(1, self.count), (2, 1)]

    async def free_anime_characters(self, *_args, **_kwargs):
        return [ROW]

    async def gacha_tiers_reached(self, _guild, _user):
        return set(self.reached)

    async def record_gacha_tier(self, _guild, _user, anime, tier):
        new = (anime, tier) not in self.reached
        self.reached.add((anime, tier))
        return new

    async def add_gacha_tickets(self, _guild, _user, count):
        self.gifts.append(("tickets", count))

    async def add_spins(self, _guild, _user, count):
        self.gifts.append(("spins", count))

    async def get_gacha_anime(self, _anime):
        return None


def run(coroutine):
    return asyncio.run(coroutine)


def test_tiers_thresholds_bonuses_and_titles():
    assert option_key(TIERS[0], "Count") == "tierBronzeCount"
    assert tier_for(4, GACHA) is None
    assert tier_for(5, GACHA)["key"] == "bronze" and tier_for(34, GACHA)["key"] == "gold"
    assert tier_for(500, {**GACHA, "tierDiamondCount": 0})["key"] == "gold"  # seuil 0 : palier désactivé
    assert bonus(GACHA, tier_for(20, GACHA), "Affinity") == 15 and bonus(GACHA, None, "Affinity") == 0
    assert title("fr", TIERS[-1], "One Piece") == "💎 Maître de One Piece"
    assert title("en", TIERS[0], "Naruto") == "🥉 Naruto fan"


def test_holder_priority_only_for_the_first_collector():
    bot = fake_bot(Collection(10))  # Argent : 5 s de priorité
    assert run(anime_holder(bot, 1, "ONE PIECE"))[0::2] == (1, 5)
    assert run(anime_holder(fake_bot(Collection(5)), 1, "ONE PIECE")) is None  # Bronze : pas de priorité

    async def no_priority(*_):
        return 0
    claim_rules.claim_priority, original = no_priority, claim_rules.claim_priority
    try:
        refusal = run(claim_rules.priority_refusal(bot, 1, 3, 2, claim_rules.time.time(), "ONE PIECE", "fr"))
        assert refusal and "<@1>" in refusal  # le n°1 de ONE PIECE passe avant le membre 3
        assert run(claim_rules.priority_refusal(bot, 1, 1, 2, claim_rules.time.time(), "ONE PIECE", "fr")) is None
        assert run(claim_rules.priority_refusal(bot, 1, 3, 2, claim_rules.time.time() - 6, "ONE PIECE", "fr")) is None
    finally:
        claim_rules.claim_priority = original


def test_affinity_pick_and_quiz_bonus():
    bot = fake_bot(Collection(35))  # Diamant : 25 % d'affinité, +50 % aux quiz
    picked = run(affinity_pick(bot, 1, 1, BY_KEY["epic"], SimpleNamespace(shuffle=random.shuffle, random=lambda: 0.1)))
    assert picked[0].name == "Nami" and picked[1] == 900
    assert run(affinity_pick(bot, 1, 1, BY_KEY["epic"], SimpleNamespace(shuffle=random.shuffle, random=lambda: 0.9))) is None
    assert run(affinity_pick(fake_bot(Collection(2)), 1, 1, BY_KEY["epic"])) is None  # aucun palier
    two = Collection(35)  # Diamant sur ONE PIECE (25 %) et Or sur Naruto (15 %) : chacun garde sa chance

    async def counts(_guild, _user):
        return [("ONE PIECE", 35), ("Naruto", 20)]
    two.gacha_anime_counts, draws, tried = counts, iter([0.5, 0.1]), []

    async def free(_guild, animes, *_args):
        tried.append(animes[0])
        return [ROW]
    two.free_anime_characters = free
    rng = SimpleNamespace(shuffle=lambda items: items.sort(reverse=True), random=lambda: next(draws))  # ONE PIECE raté, Naruto oui
    assert run(affinity_pick(fake_bot(two), 1, 1, BY_KEY["epic"], rng)) is not None and tried == ["Naruto"]
    member = SimpleNamespace(id=1, guild=SimpleNamespace(id=1))
    assert run(quiz_bonus(bot, member, "one piece")) == 50 and run(quiz_bonus(bot, member, None)) == 0


def test_favorite_fusion_gives_a_character_of_the_anime():
    cog = SimpleNamespace(bot=fake_bot(Collection(20)))  # Or : 100 % fusion favorite, 10 % saut
    member = SimpleNamespace(id=1, guild=SimpleNamespace(id=1))
    cards = [{"anime": "ONE PIECE"}] * 5
    target, picked, lines = run(favorite(cog, member, BY_KEY["common"], cards, SimpleNamespace(random=lambda: 0.05)))
    assert target.key == "epic" and picked[0].name == "Nami" and lines == ["tiers.fusion_jumped", "tiers.fusion_favorite"]
    mixed = [{"anime": "ONE PIECE"}] * 4 + [{"anime": "Naruto"}]
    assert run(favorite(cog, member, BY_KEY["common"], mixed, SimpleNamespace(random=lambda: 0))) == (BY_KEY["rare"], None, [])
    legendary = run(favorite(cog, member, BY_KEY["epic"], cards, SimpleNamespace(random=lambda: 0.05)))[0]
    assert legendary.key == "legendary"  # le saut ne va jamais jusqu'à Mythique


def test_tier_reward_is_given_once():
    database, sent, tracked = Collection(10), [], []
    bot = fake_bot(database)

    async def track(*args):
        tracked.append(args[3])

    async def send(**kwargs):
        sent.append(kwargs["embed"].description)
    tier_rewards.track, original = track, tier_rewards.track
    member = SimpleNamespace(id=1, mention="<@1>", guild=SimpleNamespace(id=1))
    try:
        run(tier_rewards.check_tiers(bot, member, SimpleNamespace(send=send)))
        run(tier_rewards.check_tiers(bot, member, SimpleNamespace(send=send)))
    finally:
        tier_rewards.track = original
    assert database.reached == {("ONE PIECE", "bronze"), ("ONE PIECE", "silver")}
    assert len(sent) == 2 and tracked == ["anime_tier", "anime_tier"] and ("tickets", 1) in database.gifts
    assert "Passionné de ONE PIECE" in sent[1] and run(database.get_balance(1, 1)) == 700  # 200 + 500 pièces
