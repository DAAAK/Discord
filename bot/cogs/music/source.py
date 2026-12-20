"""Source audio pour le vocal : yt-dlp télécharge le flux, FFmpeg ne fait que l'encoder.

Donner l'URL du flux directement à FFmpeg ne marche plus : YouTube répond 403 à FFmpeg (requête
différente de celle de yt-dlp, IPv6 au lieu de l'IPv4 liée à l'URL, PO token…), même avec les bons
en-têtes. yt-dlp, lui, télécharge comme il faut (cookies, morceaux, IPv4). Il reprend le résultat de
l'extraction déjà faite (`--load-info-json`) : pas de deuxième requête à YouTube avant de jouer.
"""
import json
import os
import subprocess
import sys
import tempfile

import discord
import yt_dlp

import config

from .cookies import COOKIE_FILE

PACKET_SECONDS = 0.02  # discord.py envoie l'Opus en paquets de 20 ms


def downloader_command(info_file: str, format_id: str | None) -> list[str]:
    command = [sys.executable, "-m", "yt_dlp", "--load-info-json", info_file, "--output", "-",
               "--quiet", "--no-warnings", "--no-progress", "--no-part", "--source-address", "0.0.0.0"]
    if format_id:
        command += ["--format", format_id]  # le format choisi à l'extraction
    if COOKIE_FILE:
        command += ["--cookies", COOKIE_FILE]
    return command


class YtdlAudio(discord.FFmpegOpusAudio):
    """Le morceau décrit par `info` (résultat de ytdl.extract_stream). `before_options` : options
    FFmpeg avant l'entrée (ex. `-ss 60` pour commencer à 1 min)."""

    def __init__(self, info: dict, *, before_options: str = "", options: str = "-vn"):
        with tempfile.NamedTemporaryFile("w", suffix=".info.json", encoding="utf-8", delete=False) as file:
            json.dump(yt_dlp.YoutubeDL.sanitize_info(info), file, default=str)
        self._info_file = file.name
        # stderr non redirigé : les erreurs de yt-dlp (403…) arrivent dans les logs du bot
        self._downloader = subprocess.Popen(downloader_command(file.name, info.get("format_id")),
                                            stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        try:
            super().__init__(self._downloader.stdout, pipe=True, executable=config.FFMPEG_PATH,
                             before_options=before_options or None, options=options)
        except Exception:
            self._stop_downloader()
            raise

    def read(self) -> bytes:
        data = super().read()
        if data:
            self.packets = getattr(self, "packets", 0) + 1
        return data

    @property
    def position(self) -> float:
        """Secondes réellement jouées : un paquet Opus = 20 ms, rien n'est lu pendant une pause."""
        return getattr(self, "packets", 0) * PACKET_SECONDS

    def _stop_downloader(self) -> None:
        downloader = getattr(self, "_downloader", None)
        if downloader is not None and downloader.poll() is None:
            downloader.kill()
            downloader.wait()
        try:
            os.remove(self._info_file)
        except OSError:
            pass

    def cleanup(self) -> None:
        super().cleanup()
        self._stop_downloader()
