from pathlib import Path

# services/images/paths.py -> project root is two levels above this package
PROJECT_ROOT = Path(__file__).resolve().parents[2]

ASSETS_PATH = PROJECT_ROOT / "assets"
