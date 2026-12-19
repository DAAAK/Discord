from pathlib import Path

BOT_DIR = Path(__file__).resolve().parents[1]
MAX_LINES = 100


def test_python_files_stay_short():
    """Règle du projet : aucun fichier .py de plus de 100 lignes (sinon, découper)."""
    too_long = [
        f"{path.relative_to(BOT_DIR)} ({count} lignes)"
        for path in BOT_DIR.rglob("*.py")
        if "tests" not in path.parts
        and (count := len(path.read_text(encoding="utf-8").splitlines())) > MAX_LINES
    ]
    assert not too_long, too_long
