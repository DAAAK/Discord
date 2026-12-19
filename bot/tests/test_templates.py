from types import SimpleNamespace

from utils.templates import fill_template

member = SimpleNamespace(mention="<@1>", display_name="Alice")
guild = SimpleNamespace(name="Mon serveur", member_count=42, members=[])


def test_placeholders_are_replaced():
    text = fill_template("{user} ({name}) rejoint {server}, {count} membres, niveau {level}", member, guild, level=3)
    assert text == "<@1> (Alice) rejoint Mon serveur, 42 membres, niveau 3"


def test_unknown_or_broken_placeholders_do_not_crash():
    # str.format planterait sur "{" seul ou {inconnu}
    assert fill_template("{ {inconnu} {user", member, guild) == "{ {inconnu} {user"


def test_message_is_truncated_to_discord_limit():
    assert len(fill_template("x" * 5000, member, guild)) == 2000
