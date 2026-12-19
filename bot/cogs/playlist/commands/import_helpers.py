import discord


class PlaylistImportHelpers:

    async def save_imported_tracks(
        self,
        interaction: discord.Interaction,
        db_playlist,
        youtube_title: str,
        tracks: list[dict],
    ) -> None:

        # Limite de sécurité
        max_tracks = 500

        ignored = 0

        if len(tracks) > max_tracks:
            ignored = len(tracks) - max_tracks
            tracks = tracks[:max_tracks]

        # PostgreSQL
        try:
            imported = await self.db.add_playlist_tracks(
                db_playlist["id"],
                tracks,
            )

        except Exception as error:
            print(f"❌ Sauvegarde playlist importée : " f"{error}")

            await interaction.followup.send(
                "❌ Une erreur est survenue pendant " "l'enregistrement des morceaux.",
                ephemeral=True,
            )
            return

        # Résultat
        embed = discord.Embed(
            title="✅ Playlist importée",
            description=(
                f"**{youtube_title}**\n\n"
                f"Les morceaux ont été ajoutés à "
                f"**{db_playlist['name']}**."
            ),
            color=discord.Color.green(),
        )

        embed.add_field(
            name="🎵 Importés",
            value=str(imported),
            inline=True,
        )

        if ignored > 0:
            embed.add_field(
                name="⚠️ Ignorés",
                value=str(ignored),
                inline=True,
            )

        embed.set_footer(text="K.R.O.T.E Playlist")

        await interaction.followup.send(
            embed=embed,
            ephemeral=True,
        )
