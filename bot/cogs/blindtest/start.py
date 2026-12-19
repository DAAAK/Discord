import asyncio

import discord
from discord import app_commands

from services.i18n import t
from utils.checks import channel_only

from cogs.games.replay import ReplayView

from .catalog import THEME_SUGGESTIONS, catalog_songs
from .game import BlindtestGame
from .tracks import songs_from_playlist, songs_from_theme


class StartBlindtestCommand:

    async def playlist_choices(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        rows = await self.bot.database.get_guild_playlists(interaction.guild_id)
        names = [row["name"] for row in rows if current.lower() in row["name"].lower()]
        return [app_commands.Choice(name=name, value=name) for name in names[:25]]

    async def theme_choices(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        """Thèmes sûrs (catalogues Disney / anime) en premier, puis le texte tapé tel quel."""
        language = await self.bot.guild_settings.language(interaction.guild_id)
        names = [name for name in THEME_SUGGESTIONS[language] if current.lower() in name.lower()]
        if current.strip() and current not in names:
            names.append(current.strip()[:100])
        return [app_commands.Choice(name=name, value=name) for name in names[:25]]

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
    )
    @app_commands.autocomplete(playlist=playlist_choices, theme=theme_choices)
    @channel_only("games")
    async def blindtest(
        self, interaction: discord.Interaction, manches: app_commands.Range[int, 1, 15] = 5,
        playlist: str | None = None, theme: str | None = None, artiste: str | None = None,
    ) -> None:
        language = await self.bot.guild_settings.language(interaction.guild_id)
        replay = ReplayView(self, self.blindtest, language, manches=manches, playlist=playlist, theme=theme, artiste=artiste)
        refusal = await self._refusal(interaction, language)

        if refusal:
            await interaction.response.send_message(refusal, ephemeral=True)
            return

        await interaction.response.defer()

        if playlist:
            songs = await songs_from_playlist(self.bot.database, interaction.guild_id, playlist)
            source = t(language, "blindtest.source_playlist", name=playlist)
        elif artiste:
            songs = await songs_from_theme(artiste, t(language, "blindtest.search_suffix"), artist=True)
            source = t(language, "blindtest.source_artist", name=artiste)
        else:
            theme = theme or t(language, "blindtest.default_theme")
            # Disney / anime : catalogue (que des bons morceaux) ; sinon recherche YouTube libre
            songs = catalog_songs(theme, language) or await songs_from_theme(theme, t(language, "blindtest.search_suffix"))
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
        await interaction.followup.send(t(language, "blindtest.started", rounds=min(manches, len(songs)), source=source,
                                          xp=xp))
        game = BlindtestGame(self.bot, interaction.channel, voice, songs, manches, language, replay, xp)
        task = asyncio.create_task(game.run())
        self.games[interaction.guild_id] = (task, interaction.user.id)
        task.add_done_callback(lambda _: self.games.pop(interaction.guild_id, None))
