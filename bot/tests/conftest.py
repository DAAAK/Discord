import os
import sys
from pathlib import Path

# Les modules du bot s'importent depuis bot/ (comme quand on lance python bot/main.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Valeurs factices pour config.py : en CI il n'y a pas de bot/.env, et en local elles passent
# avant celles du .env (load_dotenv ne remplace pas une variable déjà définie). Les tests
# n'utilisent donc jamais le vrai token ni la vraie base (celle de test : TEST_DATABASE_URL).
for name in ("DISCORD_TOKEN", "DATABASE_URL", "TWITCH_CLIENT_ID", "TWITCH_CLIENT_SECRET"):
    os.environ[name] = "test"
