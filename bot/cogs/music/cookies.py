import base64
import binascii
import os
import shutil
import tempfile
import time

# YouTube bloque souvent les serveurs d'hébergement (« Sign in to confirm you're not a bot »).
# Parade officielle de yt-dlp : des cookies d'un compte YouTube (fichier cookies.txt).
# Sur Railway, mets le contenu de cookies.txt dans YOUTUBE_COOKIES (en clair ou encodé en base64).


def _cookies_text() -> str | None:
    value = os.getenv("YOUTUBE_COOKIES", "").strip()

    if not value:
        print("⚠️ Pas de YOUTUBE_COOKIES : YouTube bloquera presque tout depuis Railway (voir le README).")
        return None

    if "\t" in value or value.startswith("#"):  # format Netscape en clair
        return value

    try:
        return base64.b64decode(value, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError):
        print("⚠️ YOUTUBE_COOKIES illisible : ni un cookies.txt, ni du base64. Ignoré.")
        return None


def _write_cookie_file() -> str | None:
    text = _cookies_text()

    if text is None:
        return None

    descriptor, path = tempfile.mkstemp(prefix="yt_cookies_", suffix=".txt")  # lisible par nous seuls
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(text if text.endswith("\n") else text + "\n")

    print(f"🍪 Cookies YouTube chargés pour yt-dlp ({cookie_report(text)}).")
    return path


# Sans ces cookies, YouTube ne voit pas de compte connecté : les cookies ne servent à rien
LOGIN_COOKIES = {"LOGIN_INFO", "SID", "__Secure-1PSID", "__Secure-3PSID"}


def cookie_report(text: str, now: float | None = None) -> str:
    """Résumé sans valeur secrète : combien de cookies YouTube, connecté ou non, expirés ou non."""
    now = time.time() if now is None else now
    rows = [line.split("\t") for line in text.splitlines() if line.strip() and not line.startswith("# ")]
    youtube = [row for row in rows if len(row) >= 7 and "youtube.com" in row[0]]
    names = {row[5] for row in youtube}
    expired = sum(1 for row in youtube if row[4].isdigit() and 0 < int(row[4]) < now)

    if not youtube:
        return "⚠️ aucun cookie youtube.com : mauvais fichier ?"
    if not names & LOGIN_COOKIES:
        return f"⚠️ {len(youtube)} cookies youtube.com mais pas de compte connecté"
    return f"{len(youtube)} cookies youtube.com, compte connecté, {expired} expiré(s)"


COOKIE_FILE = _write_cookie_file()

if shutil.which("deno") is None:  # yt-dlp ne passe plus les défis JavaScript de YouTube sans lui
    print("⚠️ Deno introuvable : YouTube risque de refuser les morceaux (voir bot/Dockerfile).")


IMPORTANT_WARNINGS = ("cookie", "challenge", "po token", "formats may be missing", "javascript", "deno", "403")


class _QuietLogger:
    """yt-dlp n'écrit rien lui-même : ses erreurs remontent en exception, et le bot les journalise
    une seule fois avec son propre message (évite les « ERROR: [youtube]… » en double)."""

    def debug(self, message: str) -> None: ...
    def info(self, message: str) -> None: ...
    def warning(self, message: str) -> None:
        # Cookies périmés, défi JavaScript non résolu, PO token manquant : ce qui fait refuser (403) un flux
        if any(word in message.lower() for word in IMPORTANT_WARNINGS):
            print(f"⚠️ yt-dlp : {message[:300]}")

    def error(self, message: str) -> None: ...


def with_cookies(options: dict) -> dict:
    """Copie des options yt-dlp : silencieuses, avec les cookies YouTube s'il y en a."""
    options = {**options, "logger": _QuietLogger()}
    return {**options, "cookiefile": COOKIE_FILE} if COOKIE_FILE else options
