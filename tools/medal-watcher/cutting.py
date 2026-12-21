"""Choisir le bon passage d'un clip Medal et le compresser pour Discord (FFmpeg).

Un clip Medal, ce sont les N dernières secondes AVANT l'appui sur la touche : l'action est donc
presque toujours à la fin. On garde par défaut les `keep` dernières secondes, puis on regarde le
son : si le moment le plus fort (tirs, kill, cris) tombe trop tôt pour être dans ce passage, on
recule le passage pour le garder, avec quelques secondes après lui.
"""
import array
import math
import os
import re
import shutil
import statistics
import subprocess
import tempfile

RATE = 8000  # Hz : assez pour mesurer le volume
STEP = 0.25  # s : une mesure de volume par quart de seconde
SMOOTH = 4  # mesures moyennées (1 s) : un bruit isolé ne compte pas
LOOK_BACK = 45  # s analysées à la fin du clip
AFTER_PEAK = 5  # s gardées après le moment le plus fort
CLEAR_PEAK = 2.0  # le pic doit être 2× plus fort que le volume habituel pour déplacer le passage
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


def loudness(video: str, start: float) -> list[float]:
    """Volume (RMS) de chaque quart de seconde, à partir de `start`."""
    command = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", f"{start:.2f}", "-i", video,
               "-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"]
    raw = subprocess.run(command, capture_output=True, creationflags=NO_WINDOW).stdout
    samples = array.array("h", raw[: len(raw) // 2 * 2])
    size = int(RATE * STEP)
    return [math.sqrt(sum(s * s for s in samples[i:i + size]) / size) for i in range(0, len(samples) - size + 1, size)]


def peak_time(levels: list[float]) -> float | None:
    """Le moment (s, depuis le début des mesures) le plus fort, s'il ressort nettement ; sinon None."""
    if len(levels) < SMOOTH * 2:
        return None
    smooth = [sum(levels[i:i + SMOOTH]) / SMOOTH for i in range(len(levels) - SMOOTH + 1)]
    best = max(range(len(smooth)), key=smooth.__getitem__)
    usual = statistics.median(smooth) or 1.0
    return (best + SMOOTH / 2) * STEP if smooth[best] >= usual * CLEAR_PEAK else None


def choose(total: float, keep: float, peak: float | None) -> tuple[float, float]:
    """(début, durée) du passage : les `keep` dernières secondes, reculées si le pic est avant."""
    keep = min(keep, total)
    end = total
    if peak is not None and peak < total - keep + 2:  # pic au tout début du passage, ou avant
        end = min(total, max(peak + AFTER_PEAK, keep))
    return end - keep, keep


def find_passage(video: str, total: float, keep: float) -> tuple[float, float]:
    origin = max(0.0, total - LOOK_BACK)
    peak = peak_time(loudness(video, origin))
    return choose(total, keep, None if peak is None else origin + peak)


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
