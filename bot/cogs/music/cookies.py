import base64
import binascii
import os
import tempfile

# YouTube bloque souvent les serveurs d'hébergement (« Sign in to confirm you're not a bot »).
# Parade officielle de yt-dlp : des cookies d'un compte YouTube (fichier cookies.txt).
# Sur Railway, mets le contenu de cookies.txt dans YOUTUBE_COOKIES (en clair ou encodé en base64).


def _cookies_text() -> str | None:
    value = os.getenv("YOUTUBE_COOKIES", "").strip()

    if not value:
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

    print("🍪 Cookies YouTube chargés pour yt-dlp.")
    return path


COOKIE_FILE = _write_cookie_file()


class _QuietLogger:
    """yt-dlp n'écrit rien lui-même : ses erreurs remontent en exception, et le bot les journalise
    une seule fois avec son propre message (évite les « ERROR: [youtube]… » en double)."""

    def debug(self, message: str) -> None: ...
    def info(self, message: str) -> None: ...
    def warning(self, message: str) -> None: ...
    def error(self, message: str) -> None: ...


def with_cookies(options: dict) -> dict:
    """Copie des options yt-dlp : silencieuses, avec les cookies YouTube s'il y en a."""
    options = {**options, "logger": _QuietLogger()}
    return {**options, "cookiefile": COOKIE_FILE} if COOKIE_FILE else options
