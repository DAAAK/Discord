"""Gacha exclusif : bouton Claim (priorité du lanceur, premier qui clique, délai), perso déjà pris, tirage libre."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from cogs.gacha import claim, draw
from cogs.gacha.anilist import Character
from cogs.gacha.claim import ClaimView
from cogs.gacha.claim_roll import GachaClaimMixin
from cogs.gacha.draw import GachaDrawMixin
from cogs.gacha.rarity import BY_KEY
from test_economy import Wallets, fake_bot

GOJO = Character(7, "Gojo", "JJK", None, None)


class Cards(Wallets):
    def __init__(self, **balances):
        super().__init__(**balances)
        self.owners, self.claims = {}, set()

    async def claim_gacha_card(self, _guild, user, card):
        return self.owners.setdefault(card["id"], user) == user  # le premier arrivé le garde

    async def take_gacha_claim(self, _guild, user, _cooldown):
        if user in self.claims:
            return datetime(2030, 1, 1, tzinfo=timezone.utc)
        self.claims.add(user)

    async def release_gacha_claim(self, _guild, user):
        self.claims.discard(user)

    async def gacha_owner(self, _guild, character_id):
        return self.owners.get(character_id)

    async def taken_gacha_ranks(self, *_):
        return set()


def member(user_id):
    return SimpleNamespace(id=user_id, mention=f"<@{user_id}>", display_name=f"u{user_id}",
                           guild=SimpleNamespace(id=1))


def click(user_id, log):
    async def send_message(text, **kwargs):
        log.append(("refused", user_id, text))

    async def edit_message(**kwargs):
        log.append(("claimed", user_id, kwargs["embed"].fields[-1].value))

    async def followup(text, **kwargs):
        log.append(("announce", user_id, text))
    return SimpleNamespace(user=member(user_id), guild_id=1, channel=None, followup=SimpleNamespace(send=followup),
                           response=SimpleNamespace(send_message=send_message, edit_message=edit_message))


def cog_with(database):
    async def reward(*_):
        return 50
    return SimpleNamespace(bot=fake_bot(database), _reward=reward)


def test_roller_has_priority_then_first_click_wins(monkeypatch):
    async def scenario():
        database, log = Cards(), []
        view = ClaimView(cog_with(database), member(1), GOJO, BY_KEY["mythic"], 3, None, "fr")
        await view.claim(click(2, log))  # pendant la priorité du lanceur : refusé
        assert log[-1][0] == "refused" and "Priorité à <@1>" in log[-1][2]

        view.started -= claim.PRIORITY_SECONDS  # priorité finie
        await view.claim(click(2, log))
        await view.claim(click(3, log))
        assert [entry[:2] for entry in log[1:]] == [("claimed", 2), ("announce", 2), ("refused", 3)]
        assert "+50 XP" in log[1][2] and database.owners == {7: 2}
        assert database.claims == {2}  # 3 n'a pas utilisé son claim

        other = ClaimView(cog_with(database), member(2), Character(8, "Miku", None, None, None), BY_KEY["rare"],
                          1200, None, "fr")
        await other.claim(click(2, log))  # 2 a déjà claim : délai
        assert log[-1][0] == "refused" and "Prochain claim" in log[-1][2]
    asyncio.run(scenario())


def test_a_taken_character_shows_its_owner_and_pays_both(monkeypatch):
    async def scenario():
        database, sent = Cards(u1=0, u5=0), []
        database.owners[7] = 5

        async def pick(*_args, **_kwargs):
            return GOJO, 3
        monkeypatch.setattr(GachaClaimMixin, "_pick", pick, raising=False)
        cog = GachaClaimMixin()
        cog.bot = fake_bot(database)

        async def followup(*args, **kwargs):
            sent.append(kwargs)
        inter = SimpleNamespace(user=member(1), guild_id=1, followup=SimpleNamespace(send=followup))
        assert await cog.roll_for_claim(inter, BY_KEY["mythic"], 60)
        text = sent[0]["embed"].fields[2].value
        assert "Appartient déjà à <@5>" in text and "view" not in sent[0]
        assert database.balances[5] == 20 and database.balances[1] == 10  # réglages par défaut
    asyncio.run(scenario())


def test_purchases_only_give_free_characters(monkeypatch):
    async def scenario():
        database = Cards()
        database.owners[7] = 5
        characters = iter([GOJO, Character(8, "Miku", None, None, None)])

        async def character_at(_rank):
            return next(characters)
        monkeypatch.setattr(draw, "character_at", character_at)
        cog = GachaDrawMixin()
        cog.bot = fake_bot(database)
        character, _ = await cog._pick(1, BY_KEY["rare"], free_only=True)
        assert character.name == "Miku"  # Gojo est déjà pris : un autre est tiré
    asyncio.run(scenario())
