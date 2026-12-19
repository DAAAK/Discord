"""Tous les messages d'un salon pendant un jeu, sans en perdre un seul.

`bot.wait_for` n'écoute que pendant qu'on attend : un message envoyé pendant que le bot fait autre
chose (changer l'image du quiz, donner les points du blind test) était perdu. Ici, un écouteur garde
chaque message dans une file dès l'ouverture, et le jeu les lit quand il veut."""
import asyncio

import discord


class MessageCollector:

    def __init__(self, bot, channel_id: int):
        self.bot, self.channel_id = bot, channel_id
        self.queue: asyncio.Queue[discord.Message] = asyncio.Queue()

    async def __aenter__(self) -> "MessageCollector":
        self.bot.add_listener(self._on_message, "on_message")
        return self

    async def __aexit__(self, *_) -> None:
        self.bot.remove_listener(self._on_message, "on_message")

    async def _on_message(self, message: discord.Message) -> None:
        if message.channel.id == self.channel_id and not message.author.bot:
            self.queue.put_nowait(message)

    async def next(self, deadline: float) -> discord.Message | None:
        """Le prochain message du salon, ou None une fois `deadline` (horloge de la boucle) passée."""
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0 and self.queue.empty():
            return None
        try:
            return await asyncio.wait_for(self.queue.get(), timeout=max(0.0, remaining))
        except asyncio.TimeoutError:
            return None
