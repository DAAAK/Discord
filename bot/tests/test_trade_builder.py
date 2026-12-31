"""/trade : choix privé des persos de chaque côté (pages de 25, sans limite), puis proposition publique."""
import asyncio
from types import SimpleNamespace

from cogs.gacha.trade_builder import TradeBuilder
from cogs.gacha.trade_view import cards_text


def member(user_id, name):
    return SimpleNamespace(id=user_id, display_name=name, mention=f"<@{user_id}>")


def collection(first, count, rarity="epic"):
    return [{"characterid": first + i, "name": f"P{first + i}", "anime": "A", "rarity": rarity} for i in range(count)]


def send_button(view):
    return next(item for item in view.children if str(getattr(item, "emoji", "")) == "📨")


def builder(mine, theirs, chosen=(set(), set()), coins=0):
    return TradeBuilder(None, member(1, "Dak"), member(2, "Yamamoto"), (mine, theirs), chosen, "fr", coins,
                        "50 pièces" if coins else None)


def test_menus_have_pages_and_the_send_button_needs_something_given():
    async def scenario():
        view = builder(collection(1, 30), collection(100, 3))
        menus = [item for item in view.children if hasattr(item, "options")]
        assert [len(menu.options) for menu in menus] == [25, 3]  # 30 persos : 2 pages de son côté
        assert send_button(view).disabled  # rien donné, pas de pièces
        assert not send_button(builder([], collection(100, 3), coins=50)).disabled  # des pièces suffisent
    asyncio.run(scenario())


def test_ticks_are_kept_across_pages_without_limit():
    async def scenario():
        view = builder(collection(1, 30), collection(100, 3), ({1}, set()))
        edits = []

        async def edit_message(content, view):
            edits.append(content)
        interaction = lambda values: SimpleNamespace(data={"values": values},
                                                     response=SimpleNamespace(edit_message=edit_message))
        page = view.sides[0][:25]
        await view._select(interaction([str(i) for i in range(1, 26)]), 0, page)  # toute la 1re page
        await view._turn(interaction([]), 0, 1)
        await view._select(interaction(["26", "30"]), 0, view.sides[0][25:])
        await view._select(interaction(["100", "102"]), 1, view.sides[1])
        assert len(view.picked(0)) == 27 and [c["name"] for c in view.picked(1)] == ["P100", "P102"]
        await view._select(interaction([]), 0, page)  # décoche la 1re page : la 2e reste
        assert [c["name"] for c in view.picked(0)] == ["P26", "P30"]
        assert "P30" in edits[-1] and "P102" in edits[-1]
    asyncio.run(scenario())


def test_long_sides_are_shortened_and_gifts_say_so():
    text = cards_text(collection(1, 80), "fr", "50 pièces")
    assert len(text) <= 1024 and "autre(s)" in text and text.endswith("💰 **50 pièces**")
    assert "cadeau" in cards_text([], "fr")
