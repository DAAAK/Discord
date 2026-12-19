from types import SimpleNamespace

from cogs.welcome.cog import WelcomeCog
from services.permissions import DEFAULT_OPTIONS

guild = SimpleNamespace(name="Saloon", member_count=12, members=[])
member = SimpleNamespace(mention="<@1>", display_name="Alice", guild=guild)


def test_card_message_is_one_of_the_server_phrases():
    options = {"cardJoinMessages": ["A {server}", "B {count}"], "cardLeaveMessages": ["C"]}
    assert {WelcomeCog._card_message(member, True, options) for _ in range(50)} == {"A Saloon", "B 12"}
    assert WelcomeCog._card_message(member, False, options) == "C"


def test_mention_becomes_the_name_on_the_image():
    assert WelcomeCog._card_message(member, True, {"cardJoinMessages": ["Salut {user} !"]}) == "Salut Alice !"


def test_default_phrases_exist():
    assert len(DEFAULT_OPTIONS["welcome"]["cardJoinMessages"]) > 1
    assert len(DEFAULT_OPTIONS["welcome"]["cardLeaveMessages"]) > 1
