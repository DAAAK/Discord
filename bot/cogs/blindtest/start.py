import asyncio

import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

from .catalog import catalog_songs
from .choices import MODES, playlist_choices, theme_choices
from .game import BlindtestGame
from .tracks import songs_from_playlist, songs_from_theme


class StartBlindtestCommand:

    async def _refusal(self, interaction: discord.Interaction, language: str) -> str | None:
        """Raison pour laquelle la partie ne peut pas commencer, sinon None."""
        voice = getattr(interaction.user, "voice", None)

        if voice is None or voice.channel is None:
            return t(language, "blindtest.need_voice")
        if interaction.guild_id in self.games:
            return t(language, "blindtest.already")
        if interaction.guild.voice_client is not None:
            return t(language, "blindtest.voice_busy")
        return None

    @app_commands.command(name="blindtest", description="Blind test en vocal : le premier qui trouve le titre gagne de l'XP.")
    @app_commands.describe(
        manches="Nombre de morceaux (1 à 15)",
        playlist="Playlist du serveur à utiliser",
        theme="Thème des morceaux (ex. rap français, années 80)",
        artiste="Seulement les morceaux de cet artiste (ex. Tiakola)",
        mode="Trouver le titre, ou compléter les paroles chantées (paroles à trous)",
    )
    @app_commands.autocomplete(playlist=playlist_choices, theme=theme_choices)
    @app_commands.choices(mode=MODES)
    @channel_only("games")
    async def blindtest(
        self, interaction: discord.Interaction, manches: app_commands.Range[int, 1, 15] = 5,
        playlist: str | None = None, theme: str | None = None, artiste: str | None = None,
        mode: app_commands.Choice[str] | None = None,
    ) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        replay = ReplayView(self, self.blindtest, language, manches=manches, playlist=playlist, theme=theme, artiste=artiste,
                            mode=mode)
        lyrics = mode is not None and mode.value == "lyrics"
        # Mode paroles : des vidéos « paroles » (calées sur l'album, comme LRCLIB) plutôt que des clips
        suffix = t(language, "blindtest.lyrics_search_suffix" if lyrics else "blindtest.search_suffix")
        refusal = await self._refusal(interaction, language)

        if refusal:
            await interaction.response.send_message(refusal, ephemeral=True)
            return

        await interaction.response.defer()

        if playlist:
            songs = await songs_from_playlist(self.bot.database, interaction.guild_id, playlist)
            source = t(language, "blindtest.source_playlist", name=playlist)
        elif artiste:
            songs = await songs_from_theme(artiste, suffix, artist=True)
            source = t(language, "blindtest.source_artist", name=artiste)
        else:
            theme = theme or t(language, "blindtest.default_theme")
            # Disney / anime : catalogue (que des bons morceaux) ; sinon recherche YouTube libre
            songs = catalog_songs(theme, language) or await songs_from_theme(theme, suffix)
            source = t(language, "blindtest.source_theme", name=theme)

        if songs is None:
            await interaction.followup.send(t(language, "blindtest.playlist_missing", name=playlist))
            return
        if not songs:
            await interaction.followup.send(t(language, "blindtest.no_songs"))
            return

        try:
            voice = await interaction.user.voice.channel.connect()
        except (discord.ClientException, asyncio.TimeoutError) as error:
            print(f"❌ Blind test : connexion au vocal impossible : {error}")
            await interaction.followup.send(t(language, "blindtest.connect_failed"))
            return

        xp = (await self.bot.guild_settings.options(interaction.guild_id, "xp"))["blindtestXp"]
        await interaction.followup.send(t(language, "blindtest.started_lyrics" if lyrics else "blindtest.started",
                                          rounds=min(manches, len(songs)), source=source, xp=xp))
        game = BlindtestGame(self.bot, interaction.channel, voice, songs, manches, language, replay, xp, lyrics)
        task = asyncio.create_task(game.run())
        self.games[interaction.guild_id] = (task, interaction.user.id)
        task.add_done_callback(lambda _: self.games.pop(interaction.guild_id, None))
