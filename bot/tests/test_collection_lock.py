"""🔒 sous /collection : seulement sur sa propre collection, et pas sur le résumé par anime."""
import asyncio
from types import SimpleNamespace

import discord

from cogs.gacha.collection_lock import LockView
from cogs.gacha.pages import CollectionView, collection_embed


def member(user_id):
    return SimpleNamespace(id=user_id, display_name="Dak", guild=SimpleNamespace(id=1),
                           display_avatar=SimpleNamespace(url="https://img/a.png"))


def cards():
    return [{"characterid": i, "name": f"P{i}", "anime": "A", "rarity": "common", "locked": i == 2} for i in (1, 2, 3)]


def test_lock_button_only_on_own_card_pages():
    async def scenario():
        summary = discord.Embed(title="résumé")
        mine = CollectionView(7, member(7), cards(), "fr", summary)
        assert mine.lock in mine.children and mine.lock.disabled  # page 0 : le résumé
        mine.page = 1
        mine._refresh()
        assert not mine.lock.disabled
        other = CollectionView(8, member(7), cards(), "fr", summary)
        assert other.lock not in other.children
    asyncio.run(scenario())


def test_locked_cards_show_a_padlock_and_the_menu_saves_them():
    async def scenario():
        shown = cards()
        assert "P2** — A 🔒" in collection_embed(member(7), shown, "fr").description
        saved, edits = [], []

        async def set_locks(guild_id, user_id, ids, locked):
            saved.append((guild_id, user_id, ids, sorted(locked)))

        async def edit_message(content, view):
            edits.append(content)
        collection = CollectionView(7, member(7), shown, "fr")
        view = LockView(collection, shown)
        assert [option.default for option in view.children[0].options] == [False, True, False]
        interaction = SimpleNamespace(data={"values": ["1", "3"]},
                                      client=SimpleNamespace(database=SimpleNamespace(set_gacha_locks=set_locks)),
                                      response=SimpleNamespace(edit_message=edit_message))
        await view._select(interaction)
        assert saved == [(1, 7, [1, 2, 3], [1, 3])] and [c["locked"] for c in shown] == [True, False, True]
        assert "2 perso(s) verrouillé(s)" in edits[0]
    asyncio.run(scenario())
