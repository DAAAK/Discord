"""Serveur de « PO token » pour YouTube (plugin yt-dlp bgutil-ytdlp-pot-provider).

YouTube demande une preuve que la requête vient d'un vrai navigateur (PO token). Ce petit serveur
la fabrique ; le plugin yt-dlp (requirements.txt) va la chercher tout seul sur 127.0.0.1:4416.
Le serveur est copié dans l'image Docker (bot/Dockerfile) et tourne dans le même conteneur que le bot,
en écoute sur localhost seulement : rien n'est exposé. En local, sans ce dossier, le bot fait sans.
"""
import os
import shutil
import subprocess
import threading
import time
import urllib.request

SERVER_HOME = os.getenv("BGUTIL_HOME", "/opt/bgutil")
PING_URL = "http://127.0.0.1:4416/ping"
WAIT_SECONDS = 60


def server_command(home: str, deno: str) -> list[str]:
    """La commande de l'image officielle (variante Deno), sans écoute sur toutes les interfaces."""
    modules = os.path.join(home, "node_modules")
    return [
        deno, "run", "--allow-env", "--allow-net",
        f"--allow-ffi={modules}", f"--allow-read={modules}",
        os.path.join(home, "src", "main.ts"),
    ]


def _answers() -> bool:
    try:
        with urllib.request.urlopen(PING_URL, timeout=2) as response:
            return response.status == 200
    except OSError:
        return False


def _report(process: subprocess.Popen) -> None:
    """Dit dans les logs si le serveur répond (sinon YouTube marche sans PO token)."""
    deadline = time.monotonic() + WAIT_SECONDS

    while time.monotonic() < deadline and process.poll() is None:
        if _answers():
            print("🔑 Serveur PO token YouTube prêt.")
            return
        time.sleep(2)

    print("⚠️ Serveur PO token YouTube injoignable : yt-dlp continue sans.")


def start_pot_server() -> subprocess.Popen | None:
    deno = shutil.which("deno")

    if deno is None or not os.path.exists(os.path.join(SERVER_HOME, "src", "main.ts")):
        return None  # en local : pas de serveur

    environment = {
        **os.environ,
        "DENO_DIR": os.path.join(SERVER_HOME, ".cache", "deno"),
        "DENO_NO_PROMPT": "1",
        "DENO_NO_UPDATE_CHECK": "1",
    }
    process = subprocess.Popen(
        server_command(SERVER_HOME, deno), cwd=SERVER_HOME, env=environment,
        stdout=subprocess.DEVNULL,  # ses erreurs (stderr) restent dans les logs
    )
    threading.Thread(target=_report, args=(process,), daemon=True).start()
    return process
