import sys
from pathlib import Path

# Les modules du bot s'importent depuis bot/ (comme quand on lance python bot/main.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
