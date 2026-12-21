"""Couper la fin d'un clip Medal et la compresser pour Discord (FFmpeg).

Un clip Medal, ce sont les N dernières secondes AVANT l'appui sur la touche : l'action est juste
avant la fin. On garde donc toujours les `keep` dernières secondes. (Chercher le moment le plus
fort au son se trompait : dans beaucoup de jeux, le bruit n'est pas l'action.)
"""
import os
import re
import shutil
import subprocess
import tempfile

AUDIO_KBPS = 128
SAFETY = 0.85
HEIGHTS = [(6000, 1080), (2500, 720), (900, 480), (0, 360)]  # (débit vidéo minimal, hauteur max)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        path = shutil.which("ffmpeg")
        if not path:
            raise SystemExit("FFmpeg introuvable : pip install -r requirements.txt")
        return path


def duration(video: str) -> float:
    result = subprocess.run([ffmpeg(), "-hide_banner", "-i", video], capture_output=True, text=True,
                            errors="replace", creationflags=NO_WINDOW)
    match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
    if not match:
        raise RuntimeError(f"Durée illisible : {video}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def last_seconds(total: float, keep: float) -> tuple[float, float]:
    """(début, durée) : les `keep` dernières secondes du clip (tout le clip s'il est plus court)."""
    keep = min(keep, total)
    return total - keep, keep


def encode(video: str, start: float, seconds: float, max_bytes: int) -> str:
    """Le passage en mp4 sous `max_bytes` : chemin d'un fichier temporaire (à supprimer après)."""
    kbps = int(max_bytes * 8 * SAFETY / seconds / 1000) - AUDIO_KBPS
    descriptor, output = tempfile.mkstemp(prefix="medal_", suffix=".mp4")
    os.close(descriptor)
    for _ in range(3):
        height = next(height for floor, height in HEIGHTS if kbps >= floor)
        command = [
            ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{start:.2f}", "-i", video,
            "-t", f"{seconds:.2f}", "-vf", f"scale=-2:'min({height},ih)'", "-c:v", "libx264", "-preset", "fast",
            "-b:v", f"{kbps}k", "-maxrate", f"{kbps}k", "-bufsize", f"{kbps * 2}k",
            "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k", "-ac", "2", "-movflags", "+faststart", output,
        ]
        subprocess.run(command, check=True, capture_output=True, creationflags=NO_WINDOW)
        if os.path.getsize(output) <= max_bytes:
            return output
        kbps = int(kbps * 0.7)
    os.remove(output)
    raise RuntimeError("Passage trop lourd même compressé : baisse « seconds » dans config.json")
