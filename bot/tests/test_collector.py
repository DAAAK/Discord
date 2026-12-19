import asyncio
from types import SimpleNamespace

from utils.collector import MessageCollector


def test_messages_sent_while_the_game_is_busy_are_not_lost():
    async def scenario():
        listeners = []
        bot = SimpleNamespace(add_listener=lambda f, _n: listeners.append(f),
                              remove_listener=lambda f, _n: listeners.remove(f))

        def message(text, channel=10, is_bot=False):
            return SimpleNamespace(content=text, channel=SimpleNamespace(id=channel), author=SimpleNamespace(bot=is_bot))

        loop = asyncio.get_running_loop()
        async with MessageCollector(bot, 10) as messages:
            await asyncio.sleep(0.05)  # le jeu change l'image pendant ce temps…
            for m in (message("neru"), message("autre salon", channel=11), message("bot", is_bot=True), message("nero")):
                await listeners[0](m)  # … et les joueurs écrivent quand même
            first = await messages.next(loop.time() + 1)
            second = await messages.next(loop.time() + 1)
            assert (first.content, second.content) == ("neru", "nero")
            assert await messages.next(loop.time() + 0.05) is None  # plus rien : fin du temps

        assert listeners == []  # l'écouteur est retiré à la fin

    asyncio.run(scenario())


def test_quiz_catches_the_right_answer_sent_during_an_image_change(monkeypatch):
    from cogs.games.quiz import obscure
    from cogs.games.quiz.picture import name_answers
    from cogs.games.words.rounds import wait_answer

    monkeypatch.setattr(obscure, "STAGE_SECONDS", 0.05)

    async def scenario():
        listeners, edits = [], []
        bot = SimpleNamespace(add_listener=lambda f, _n: listeners.append(f),
                              remove_listener=lambda f, _n: listeners.remove(f))

        async def edit(**kwargs):  # changement d'image : les joueurs écrivent pendant ce temps
            edits.append(kwargs)
            for text in ("neru", "nero"):
                await listeners[0](SimpleNamespace(content=text, channel=SimpleNamespace(id=10),
                                                   author=SimpleNamespace(bot=False)))

        picture = obscure.Image.new("RGB", (40, 60))
        winner, seconds = await wait_answer(bot, 10, name_answers("Kuro Nero"), 1,
                                            obscure.sharpen_picture(SimpleNamespace(edit=edit), picture, "fr"))
        assert winner is not None and winner.content == "nero" and obscure.stage_at(seconds) == 1

    asyncio.run(scenario())
