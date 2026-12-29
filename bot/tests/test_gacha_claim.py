"""Gacha exclusif : bouton Claim (priorité du lanceur, premier qui clique, délai), perso déjà pris, tirage libre."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

from cogs.gacha import claim, claim_rules, draw
from cogs.gacha.anilist import Character
from cogs.gacha.claim import ClaimButton
from cogs.gacha.claim_roll import GachaClaimMixin
from cogs.gacha.draw import GachaDrawMixin
from cogs.gacha.rarity import BY_KEY
from cogs.gacha.roll import card_embed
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

    async def next_gacha_claim(self, _guild, user, _cooldown):
        return datetime(2030, 1, 1, tzinfo=timezone.utc) if user in self.claims else None

    async def release_gacha_claim(self, _guild, user):
        self.claims.discard(user)

    async def gacha_owner(self, _guild, character_id):
        return self.owners.get(character_id)

    async def gacha_anime_collectors(self, _guild, _anime, _limit=10):  # paliers par anime : personne ici
        return []

    async def gacha_anime_count(self, *_):
        return 0

    async def gacha_anime_counts(self, *_):
        return []

    async def free_anime_characters(self, *_args, **_kwargs):
        return []

    async def taken_gacha_ranks(self, *_):
        return set()


def member(user_id):
    return SimpleNamespace(id=user_id, mention=f"<@{user_id}>", display_name=f"u{user_id}",
                           guild=SimpleNamespace(id=1))


def click(user_id, log, database, message):
    async def send_message(text, **kwargs):
        log.append(("refused", user_id, text))

    async def edit_message(**kwargs):
        message.embeds, message.view = [kwargs["embed"]], kwargs["view"]
        log.append(("claimed", user_id, kwargs["embed"].fields[claim.LINES_FIELD].value))

    async def followup(text, ephemeral=False, **kwargs):
        log.append(("refused" if ephemeral else "announce", user_id, text))

    async def defer():
        log.append(("deferred", user_id, ""))

    async def reward(*_):
        return 50
    client = fake_bot(database)
    client.get_cog = lambda name: SimpleNamespace(_reward=reward) if name == "GachaCog" else None
    # Comme Discord : le clic est accusé tout de suite (defer), la carte est modifiée ensuite
    return SimpleNamespace(user=member(user_id), guild_id=1, channel=None, client=client, message=message,
                           followup=SimpleNamespace(send=followup), edit_original_response=edit_message,
                           response=SimpleNamespace(send_message=send_message, defer=defer))


def card_message(character, rarity, rank, rolls_left=None):
    async def edit(**kwargs):
        message.view = kwargs["view"]
    embed = card_embed(character, rarity, rank, "fr", ["🎴 Libre !"], rolls_left)
    message = SimpleNamespace(embeds=[embed], view="claim", edit=edit)
    return message


def test_no_priority_by_default_anyone_can_claim_at_once():
    async def scenario():
        database, log = Cards(), []
        button = ClaimButton.view(7, BY_KEY["mythic"], 3, 1, "fr").children[0]
        await button.callback(click(2, log, database, card_message(GOJO, BY_KEY["mythic"], 3)))
        assert log[1][0] == "claimed" and database.owners == {7: 2}
    asyncio.run(scenario())


def test_roller_has_priority_then_first_click_wins(monkeypatch):
    async def ten_seconds(*_):
        return 10
    monkeypatch.setattr(claim_rules, "claim_priority", ten_seconds)  # réglée sur le site

    async def scenario():
        database, log = Cards(), []
        message = card_message(GOJO, BY_KEY["mythic"], 3, rolls_left="🎲 4/5")
        button = ClaimButton.view(7, BY_KEY["mythic"], 3, 1, "fr").children[0]
        await button.callback(click(2, log, database, message))  # pendant la priorité du lanceur : refusé
        assert log[-1][0] == "refused" and "Priorité à <@1>" in log[-1][2]

        button.started -= 10  # priorité finie
        await button.callback(click(2, log, database, message))
        await button.callback(click(3, log, database, message))
        assert [entry[:2] for entry in log[1:]] == [("deferred", 2), ("claimed", 2), ("announce", 2),
                                                    ("deferred", 3), ("refused", 3)]
        assert "+50 XP" in log[2][2] and "**Gojo**" in log[3][2] and database.owners == {7: 2}
        assert database.claims == {2}  # 3 n'a pas utilisé son claim
        assert message.view is None and len(message.embeds[0].fields) == 4  # les tirages restants restent affichés

        miku = Character(8, "Miku", None, None, None)
        other = ClaimButton.view(8, BY_KEY["rare"], 1200, 2, "fr").children[0]
        await other.callback(click(2, log, database, card_message(miku, BY_KEY["rare"], 1200)))  # déjà claim : délai
        assert log[-1][0] == "refused" and "Prochain claim" in log[-1][2]
    asyncio.run(scenario())


def test_the_button_never_expires_and_survives_a_restart():
    async def scenario():
        database, log = Cards(), []
        button = ClaimButton.view(7, BY_KEY["mythic"], 3, 1, "fr").children[0]
        assert button.item.custom_id.startswith("gacha:claim:7:mythic:3:1:")
        # Après un redémarrage, discord.py recrée le bouton depuis son custom_id, des jours plus tard
        match = ClaimButton.__discord_ui_compiled_template__.fullmatch("gacha:claim:7:mythic:3:1:1000")
        revived = await ClaimButton.from_custom_id(None, button.item, match)
        message = card_message(GOJO, BY_KEY["mythic"], 3)
        await revived.callback(click(4, log, database, message))
        assert log[1][0] == "claimed" and database.owners == {7: 4}
    asyncio.run(scenario())


def test_a_character_taken_elsewhere_removes_the_button():
    async def scenario():
        database, log = Cards(), []
        database.owners[7] = 5  # même perso tiré deux fois, claim sur l'autre message
        message = card_message(GOJO, BY_KEY["mythic"], 3)
        button = ClaimButton.view(7, BY_KEY["mythic"], 3, 1, "fr").children[0]
        await button.callback(click(1, log, database, message))
        assert log[-1][0] == "refused" and message.view is None and database.claims == set()
    asyncio.run(scenario())


def test_the_card_is_read_back_from_the_embed():
    rarity = BY_KEY["epic"]
    full = card_embed(Character(9, "Rem", "Re:Zero", "https://img/rem.png", "https://anilist/rem"), rarity, 40, "fr")
    assert claim.character_from_embed(full, 9, rarity, "fr") == Character(
        9, "Rem", "Re:Zero", "https://img/rem.png", "https://anilist/rem")
    bare = card_embed(Character(10, "X", None, None, None), rarity, 41, "fr")
    assert claim.character_from_embed(bare, 10, rarity, "fr") == Character(10, "X", None, None, None)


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
        assert await cog.roll_for_claim(inter, BY_KEY["mythic"], "🎲 4/5")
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


def test_a_free_character_shows_when_the_roller_can_claim_again(monkeypatch):
    async def scenario():
        database, sent = Cards(), []

        async def pick(*_args, **_kwargs):
            return GOJO, 3
        monkeypatch.setattr(GachaClaimMixin, "_pick", pick, raising=False)
        cog = GachaClaimMixin()
        cog.bot = fake_bot(database)

        async def followup(*args, **kwargs):
            sent.append(kwargs)
        inter = SimpleNamespace(user=member(1), guild_id=1, followup=SimpleNamespace(send=followup))
        await cog.roll_for_claim(inter, BY_KEY["mythic"], None)
        database.claims.add(1)  # il vient de claim un perso
        await cog.roll_for_claim(inter, BY_KEY["mythic"], None)
        first, second = (" ".join(f.value for f in s["embed"].fields) for s in sent)
        assert "<@1> peut claim maintenant" in first
        assert "Prochain claim de <@1> : <t:1893456000:R>" in second
    asyncio.run(scenario())
