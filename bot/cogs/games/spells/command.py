"""/devine-sort : l'icône d'un sort de Dofus ou de Wakfu ; le premier qui écrit le nom exact du sort (Dofus)
ou sa classe gagne. À la moitié du temps, un indice : la description du sort (Dofus) ou les lettres de la classe."""
import asyncio
from io import BytesIO

import discord
from discord import app_commands
from PIL import Image

from cogs.blindtest.answers import normalize
from services.gods import with_bonus
from services.i18n import t
from services.rubilax import failure_quip
from utils.checks import channel_only

from cogs.games.quiz.picture import download_picture
from cogs.games.replay import ReplayView
from cogs.games.words.rounds import hint, reward_winner, wait_answer

from .data import Spell, pick_spell

SECONDS = 40
ICON_SIZE = 192
GAMES = {"dofus": "Dofus", "wakfu": "Wakfu"}


def icon_file(picture: Image.Image) -> discord.File:
    buffer = BytesIO()
    picture.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS).save(buffer, "PNG")
    buffer.seek(0)
    return discord.File(buffer, filename="sort.png")


async def _send_hint(channel, spell: Spell, find: str, language: str, seconds: float) -> None:
    await asyncio.sleep(seconds / 2)
    if (text := spell.hint(language, find)) is not None:
        klass = "" if find == "class" else t(language, "spells.of_class", name=spell.class_name(language))
        await channel.send(t(language, "spells.hint", klass=klass, text=text))
    else:
        await channel.send(t(language, "words.hint", hint=hint(normalize(spell.class_name(language)).upper())))


def reveal(spell: Spell, find: str, language: str) -> str:
    if find == "class":
        return t(language, "spells.reveal_class", name=spell.class_name(language), spell=spell.name(language))
    return t(language, "spells.reveal_spell", name=spell.name(language), klass=spell.class_name(language))


class SpellQuizCommand:

    @app_commands.command(name="devine-sort", description="Devine le sort de Dofus ou de Wakfu caché derrière une icône.")
    @app_commands.describe(jeu="Dofus ou Wakfu.", trouver="Le nom exact du sort, ou sa classe (Wakfu : la classe).")
    @app_commands.choices(jeu=[app_commands.Choice(name=name, value=key) for key, name in GAMES.items()], trouver=[
        app_commands.Choice(name="Le sort", value="spell"), app_commands.Choice(name="La classe", value="class")])
    @channel_only("games")
    async def devine_sort(self, interaction: discord.Interaction, jeu: app_commands.Choice[str] | None = None,
                          trouver: app_commands.Choice[str] | None = None) -> None:
        guild_id, channel = interaction.guild_id, interaction.channel
        language = await self.bot.guild_settings.language(guild_id)
        game = jeu.value if jeu else "dofus"
        find = "class" if game == "wakfu" else (trouver.value if trouver else "spell")

        if channel.id in self.quiz_channels:
            await interaction.response.send_message(t(language, "quiz.running"), ephemeral=True)
            return
        self.quiz_channels.add(channel.id)
        try:
            await interaction.response.defer()
            spell = pick_spell(guild_id, game)
            if (picture := await download_picture(spell.icon_url)) is None:
                await interaction.followup.send(t(language, "spells.unavailable"))
                return
            seconds = await with_bonus(self.bot, guild_id, interaction.user.id, "time", SECONDS)  # Xélor
            await interaction.followup.send(t(language, f"spells.question_{find}", game=GAMES[game], seconds=seconds),
                                            file=icon_file(picture))
            winner, _ = await wait_answer(self.bot, channel.id, spell.answers(find), seconds,
                                          _send_hint(channel, spell, find, language, seconds))
            replay = await ReplayView.create(self, self.devine_sort, guild_id, jeu=jeu, trouver=trouver)
            answer = reveal(spell, find, language)
            if winner is None:
                text = t(language, "spells.timeout", answer=answer) + await failure_quip(self.bot, guild_id, language)
            else:
                text = t(language, "spells.found", user=winner.author.mention, answer=answer)
                text += await reward_winner(self.bot, winner, language, "spellWin", "spellXp")
            replay.message = await channel.send(text, view=replay)
        finally:
            self.quiz_channels.discard(channel.id)
