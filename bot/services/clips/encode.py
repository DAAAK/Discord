"""Couper un passage et le compresser pour qu'il passe sous la limite d'envoi de Discord.

Le débit vidéo est calculé à partir de la durée et de la taille permise (10 Mo sans boost, 50 Mo au
niveau 2, 100 Mo au niveau 3) ; la définition baisse si le débit est trop faible pour rester net.
"""
import asyncio
import os
import tempfile

import config

from .errors import ClipError

AUDIO_KBPS = 96
SAFETY = 0.85  # marge : le débit d'un encodage n'est jamais exactement celui demandé
MIN_KBPS = 250  # en dessous, l'image serait illisible : passage trop long pour la limite
HEIGHTS = [(4500, 1080), (1500, 720), (600, 480), (0, 360)]  # (débit vidéo minimal, hauteur max)
TIMEOUT = 300


def video_kbps(seconds: float, max_bytes: int) -> int:
    return int(max_bytes * 8 * SAFETY / seconds / 1000) - AUDIO_KBPS


def ffmpeg_command(video: str, start: float, seconds: float, kbps: int, output: str) -> list[str]:
    height = next(height for floor, height in HEIGHTS if kbps >= floor)
    return [
        config.FFMPEG_PATH, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{start:.2f}", "-i", video, "-t", f"{seconds:.2f}",
        "-vf", f"scale=-2:'min({height},ih)'",
        "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps * 2}k",
        "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ac", "2", "-movflags", "+faststart", output,
    ]


async def _run(command: list[str]) -> None:
    process = await asyncio.create_subprocess_exec(*command, stdout=asyncio.subprocess.DEVNULL,
                                                   stderr=asyncio.subprocess.PIPE)
    try:
        _, errors = await asyncio.wait_for(process.communicate(), TIMEOUT)
    except asyncio.TimeoutError:
        process.kill()
        raise ClipError("clip.failed") from None
    if process.returncode != 0:
        print(f"⚠️ Découpe de clip impossible : {errors.decode(errors='replace')[-300:]}")
        raise ClipError("clip.failed")


async def cut(video: str, start: float, seconds: float, max_bytes: int) -> str:
    """Le passage en mp4, sous `max_bytes` : chemin d'un fichier temporaire (à supprimer après)."""
    kbps = video_kbps(seconds, max_bytes)
    if kbps < MIN_KBPS:
        raise ClipError("clip.too_big", size=max_bytes // 1_000_000)

    descriptor, output = tempfile.mkstemp(prefix="clip_", suffix=".mp4")
    os.close(descriptor)
    try:
        for attempt in range(2):  # trop gros malgré la marge : une deuxième fois, moins de débit
            await _run(ffmpeg_command(video, start, seconds, kbps, output))
            if os.path.getsize(output) <= max_bytes:
                return output
            kbps = int(kbps * 0.7)
        raise ClipError("clip.too_big", size=max_bytes // 1_000_000)
    except BaseException:
        os.remove(output)
        raise
