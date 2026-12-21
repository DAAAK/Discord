"""Poste automatiquement chaque nouveau clip Medal dans le salon des clips du serveur Discord.

Surveille le dossier des clips de Medal (<dossier Medal>\\Clips\\<Jeu>\\MedalTV<Jeu><date>.mp4).
Pour chaque nouveau clip enregistré avec la touche (pas les découpes faites dans Medal) : attend
que le fichier soit fini, choisit le passage (cutting.py), le compresse et l'envoie au site, qui
le fait poster par le bot. Réglages : config.json (voir config.example.json et README.md).

    python medal_watcher.py            surveille (Ctrl+C pour arrêter)
    python medal_watcher.py --test F   choisit et coupe le passage du fichier F, sans rien envoyer
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import cutting

HERE = Path(__file__).resolve().parent
SEEN_FILE = HERE / "seen.json"
MEDAL_SETTINGS = Path(os.path.expandvars(r"%APPDATA%\Medal\store\settings.json"))
DEFAULTS = {"seconds": 30, "max_mb": 10, "poll_seconds": 3, "clips_folder": ""}
STABLE_SECONDS = 4  # le fichier ne grossit plus depuis ce temps : Medal a fini de l'écrire
GIVE_UP_AFTER = 300  # s : clip toujours pas prêt, on l'oublie
RECORDING = re.compile(r"^MedalTV.+\d{17}\.mp4$", re.IGNORECASE)  # sans suffixe : pas une découpe
RETRIES = [10, 60, 300]  # s d'attente avant de réessayer un envoi raté (bot qui redémarre…)


def log(text: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {text}", flush=True)


def load_config() -> dict:
    path = HERE / "config.json"
    if not path.exists():
        raise SystemExit("config.json manquant : copie config.example.json en config.json et remplis-le.")
    config = {**DEFAULTS, **json.loads(path.read_text(encoding="utf-8"))}
    if not config.get("site_url") or not config.get("key"):
        raise SystemExit("config.json : site_url et key sont obligatoires.")
    return config


def clips_folder(config: dict) -> Path:
    """Le dossier choisi dans config.json, sinon celui réglé dans Medal (« Dossier des clips »)."""
    if config.get("clips_folder"):
        return Path(config["clips_folder"])
    try:
        settings = json.loads(MEDAL_SETTINGS.read_text(encoding="utf-8"))
        root = (settings.get("recorder") or {}).get("clipFolder") or r"C:\Medal"
    except (OSError, ValueError):
        root = r"C:\Medal"
    return Path(root) / "Clips"


def recordings(folder: Path) -> set[str]:
    """Les clips enregistrés avec la touche : « MedalTV<Jeu><date>.mp4 », sans suffixe de découpe
    (« -trim- », « -tr-edit », « -<n°> » : faits dans l'éditeur de Medal)."""
    return {str(path) for path in folder.glob("*/*.mp4") if RECORDING.match(path.name)}


def wait_until_written(path: str) -> bool:
    deadline, last, stable_since = time.time() + GIVE_UP_AFTER, -1, time.time()
    while time.time() < deadline:
        size = os.path.getsize(path) if os.path.exists(path) else -1
        if size != last:
            last, stable_since = size, time.time()
        elif size > 0 and time.time() - stable_since >= STABLE_SECONDS:
            return True
        time.sleep(1)
    return False


def upload(config: dict, video: str, seconds: float, title: str, game: str) -> dict:
    query = urllib.parse.urlencode({"seconds": f"{seconds:.1f}", "title": title, "game": game})
    request = urllib.request.Request(
        f"{config['site_url'].rstrip('/')}/api/clips/upload?{query}", data=Path(video).read_bytes(), method="POST",
        headers={"Authorization": f"Bearer {config['key']}", "Content-Type": "video/mp4"})
    with urllib.request.urlopen(request, timeout=420) as response:
        return json.loads(response.read())


def send(config: dict, video: str, seconds: float, title: str, game: str) -> None:
    for wait in [*RETRIES, None]:
        try:
            posted = upload(config, video, seconds, title, game)
            log(f"✅ Posté dans #{posted.get('channel')} : {posted.get('url')}")
            return
        except urllib.error.HTTPError as error:
            message = json.loads(error.read() or b"{}").get("error", error.reason)
            if error.code < 500:  # refus (clé, salon…) : réessayer ne changera rien
                log(f"❌ Refusé ({error.code}) : {message}")
                return
            log(f"⚠️ Le site répond {error.code} ({message})")
        except (urllib.error.URLError, TimeoutError) as error:
            log(f"⚠️ Site injoignable : {error}")
        if wait is not None:
            log(f"   nouvel essai dans {wait} s")
            time.sleep(wait)
    log("❌ Abandon de ce clip après plusieurs essais.")


def prepare(config: dict, path: str, known_duration: float | None = None) -> tuple[str, float]:
    total = known_duration or cutting.duration(path)
    start, seconds = cutting.last_seconds(total, float(config["seconds"]))
    log(f"✂️ Passage {start:.1f} s → {start + seconds:.1f} s (clip de {total:.0f} s)")
    return cutting.encode(path, start, seconds, int(float(config["max_mb"]) * 1_000_000)), seconds


def handle(config: dict, path: str) -> None:
    game = Path(path).parent.name  # Medal range chaque clip dans le dossier de son jeu
    log(f"🎬 Nouveau clip : {game} ({Path(path).name})")
    if not wait_until_written(path):
        log("⚠️ Fichier jamais terminé : ignoré.")
        return
    video, seconds = prepare(config, path)
    try:
        send(config, video, seconds, "", game)
    finally:
        os.remove(video)


def single_instance() -> bool:
    """Un seul programme à la fois (sinon chaque clip serait posté plusieurs fois) : verrou sur
    watcher.lock, gardé ouvert tant que le programme tourne et libéré par Windows à sa fin."""
    import msvcrt
    global _LOCK
    _LOCK = open(HERE / "watcher.lock", "w")
    try:
        msvcrt.locking(_LOCK.fileno(), msvcrt.LK_NBLCK, 1)
        return True
    except OSError:
        return False


def watch(config: dict) -> None:
    if not single_instance():
        log("ℹ️ Déjà lancé : cette copie s'arrête.")
        return
    folder = clips_folder(config)
    if not folder.is_dir():
        raise SystemExit(f"Dossier des clips introuvable : {folder} (règle clips_folder dans config.json)")
    seen = set(json.loads(SEEN_FILE.read_text(encoding="utf-8"))) if SEEN_FILE.exists() else recordings(folder)
    SEEN_FILE.write_text(json.dumps(sorted(seen)), encoding="utf-8")  # 1er lancement : anciens clips ignorés
    log(f"👀 Surveillance de {folder} ({len(seen)} clips déjà là). Ctrl+C pour arrêter.")
    while True:
        for path in sorted(recordings(folder) - seen):
            seen.add(path)
            SEEN_FILE.write_text(json.dumps(sorted(seen)), encoding="utf-8")
            try:
                handle(config, path)
            except Exception as error:  # un clip raté ne doit pas arrêter la surveillance
                log(f"❌ Clip non traité : {error}")
        time.sleep(float(config["poll_seconds"]))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--test":
        output, _ = prepare({**DEFAULTS, **(json.loads((HERE / "config.json").read_text(encoding="utf-8"))
                                            if (HERE / "config.json").exists() else {})}, sys.argv[2])
        log(f"Passage coupé (rien n'est envoyé) : {output}")
    else:
        try:
            watch(load_config())
        except KeyboardInterrupt:
            log("Arrêt.")
