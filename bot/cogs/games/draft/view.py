"""Partie de /draft en cours : un bouton par stat encore libre (+ « Passer »), seul le joueur dont c'est le tour
clique. Contre le bot, K.R.O.T.E place ses persos juste après chaque choix du joueur."""
import discord

from services.i18n import t

from cogs.games.replay import ReplayView

from .embeds import game_embed
from .ending import ending
from .pool import STATS, stat_label
from .rules import BOT, Draft

TURN_SECONDS = 120  # sans clic pendant 2 minutes, les stats restantes sont remplies au hasard


class DraftView(discord.ui.View):

    def __init__(self, cog, draft: Draft, members: dict, language: str, bet: int | None, options: dict | None):
        super().__init__(timeout=TURN_SECONDS)
        self.cog, self.draft, self.members, self.language = cog, draft, members, language
        self.bet, self.options = bet, options
        self.guild_id = next(iter(members.values())).guild.id
        self.message: discord.Message | None = None
        self.finished = False
        draft.play_bots()
        self.refresh()

    def embed(self) -> discord.Embed:
        return game_embed(self.language, self.draft, self.members)

    def refresh(self) -> None:
        self.clear_items()
        free = self.draft.free(self.draft.player)
        for key in STATS:
            button = discord.ui.Button(label=stat_label(self.language, key), disabled=key not in free,
                                       style=discord.ButtonStyle.primary)
            button.callback = self._placer(key)
            self.add_item(button)
        skips = self.draft.skips[self.draft.player]
        skip = discord.ui.Button(label=t(self.language, "draft.skip", count=skips), emoji="🔄",
                                 style=discord.ButtonStyle.secondary, disabled=skips <= 0, row=1)
        skip.callback = self._skip
        self.add_item(skip)

    def _placer(self, key: str):
        async def callback(interaction: discord.Interaction) -> None:
            if self.finished or key not in self.draft.free(self.draft.player):
                await interaction.response.defer()
                return
            self.draft.place(key)
            self.draft.play_bots()
            await (self.finish(interaction) if self.draft.done else self.update(interaction))
        return callback

    async def _skip(self, interaction: discord.Interaction) -> None:
        if not self.finished:
            self.draft.skip()
        await self.update(interaction)

    async def update(self, interaction: discord.Interaction) -> None:
        self.refresh()
        await interaction.response.edit_message(embed=self.embed(), view=self)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.draft.player:
            return True
        key = "draft.not_your_turn" if interaction.user.id in self.draft.players else "games.not_your_game"
        await interaction.response.send_message(t(self.language, key), ephemeral=True)
        return False

    async def on_timeout(self) -> None:
        if not self.finished:
            self.draft.fill_randomly()
            await self.finish(None, timed_out=True)

    async def finish(self, interaction: discord.Interaction | None, timed_out: bool = False) -> None:
        self.finished = True
        self.stop()
        if interaction is not None:  # l'image du résultat peut prendre plus de 3 s : on répond tout de suite
            await interaction.response.defer()
        embed, board = await ending(self, getattr(interaction, "channel", None), timed_out)
        draft = self.draft
        replay = None
        if draft.players[1] == BOT:  # rejouer contre le bot avec la même mise
            replay = await ReplayView.create(self.cog, self.cog.draft, self.guild_id, adversaire=None, mise=self.bet)
        edit = interaction.edit_original_response if interaction is not None else getattr(self.message, "edit", None)
        try:
            if edit is not None:
                await edit(embed=embed, view=replay, attachments=[board] if board else [])
        except discord.HTTPException:
            pass
        if replay is not None:
            replay.message = self.message
