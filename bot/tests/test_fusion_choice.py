"""/fusion : choisir les 5 persos à fondre quand on en a plus (menu, pages de 25, 5 au plus)."""
import asyncio
from types import SimpleNamespace

import discord

import cogs.gacha.fusion_view as fusion_view
from cogs.gacha.fusion_view import FusionView
from cogs.gacha.rarity import BY_KEY


def cards(count):
    """Du moins populaire au plus populaire, comme gacha_fusion_cards."""
    return [{"characterid": i, "name": f"Perso {i}", "anime": None, "popularityrank": 5000 - i} for i in range(1, count + 1)]


class Interaction:
    def __init__(self, values=()):
        self.data = {"values": [str(v) for v in values]}
        self.edits = []
        self.response = SimpleNamespace(edit_message=self._edit)

    async def _edit(self, **kwargs):
        self.edits.append(kwargs)


def menu(view):
    return next(item for item in view.children if isinstance(item, discord.ui.Select))


def fire(view):
    return next(item for item in view.children if getattr(item, "emoji", None) and str(item.emoji) == "🔥")


def test_exactly_five_cards_need_no_menu():
    async def scenario():
        view = FusionView(None, BY_KEY["common"], cards(5), "fr")
        assert not any(isinstance(item, discord.ui.Select) for item in view.children)
        assert not fire(view).disabled and "Perso 5" in view.content()
    asyncio.run(scenario())


def test_pick_other_cards_across_pages_and_never_more_than_five():
    async def scenario():
        view = FusionView(None, BY_KEY["common"], cards(30), "fr")
        assert view.chosen == [1, 2, 3, 4, 5] and len(menu(view).options) == 25 and menu(view).max_values == 5
        assert [o.value for o in menu(view).options if o.default] == ["1", "2", "3", "4", "5"]
        assert "5/5 choisis, sur 30" in view.content()

        await menu(view).callback(Interaction([1, 2, 3, 4]))  # on retire le 5
        assert view.chosen == [1, 2, 3, 4] and fire(view).disabled

        await view._turn(Interaction(), 1)  # page 2 : persos 26 à 30
        assert [o.value for o in menu(view).options] == ["26", "27", "28", "29", "30"]
        await menu(view).callback(Interaction([28, 29]))  # 6 en tout : refusé
        assert view.chosen == [1, 2, 3, 4] and "maximum" in view.content()
        await menu(view).callback(Interaction([29]))
        assert view.chosen == [1, 2, 3, 4, 29] and not fire(view).disabled
        assert "Perso 29" in view.content() and "Perso 5 " not in view.content()
    asyncio.run(scenario())


def test_confirm_fuses_the_chosen_cards(monkeypatch):
    fused = []

    async def fake_fuse(_cog, _interaction, source, picked, _language):
        fused.append((source.key, [card["characterid"] for card in picked]))
    monkeypatch.setattr(fusion_view, "fuse", fake_fuse)

    async def scenario():
        view = FusionView(None, BY_KEY["rare"], cards(8), "fr")
        await menu(view).callback(Interaction([8, 7, 6, 5, 4]))
        await fire(view).callback(Interaction())
    asyncio.run(scenario())
    assert fused == [("rare", [4, 5, 6, 7, 8])]
