"""Options d'entrée de FFmpeg pour lire un flux YouTube (placées avant `-i`).

Certaines URL de YouTube refusent (403) une requête « tout le fichier » et n'acceptent que des
morceaux : `-request_size` fait lire FFmpeg par morceaux, comme yt-dlp. Les en-têtes HTTP sont
ceux avec lesquels yt-dlp a obtenu l'URL.
"""
import shlex
import subprocess
from functools import lru_cache

import config

REQUEST_SIZE = 1_000_000  # octets par requête


@lru_cache(maxsize=1)
def supports_request_size() -> bool:
    """L'option existe depuis FFmpeg 7.1 ; un FFmpeg plus ancien refuserait de démarrer avec."""
    try:
        result = subprocess.run([config.FFMPEG_PATH, "-hide_banner", "-h", "protocol=http"],
                                capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False

    return "-request_size" in result.stdout


def ffmpeg_input_options(headers: dict[str, str]) -> str:
    options = [f"-request_size {REQUEST_SIZE}"] if supports_request_size() else []
    agent = headers.get("User-Agent") or headers.get("user-agent")
    lines = "".join(f"{key}: {value}\r\n" for key, value in headers.items() if key.lower() != "user-agent")

    if agent:
        options.append(f"-user_agent {shlex.quote(agent)}")
    if lines:
        options.append(f"-headers {shlex.quote(lines)}")

    return " ".join(options)
