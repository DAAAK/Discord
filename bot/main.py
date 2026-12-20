import sys
from pathlib import Path

# Les modules du bot (config, core, cogs...) sont dans ce dossier : on l'ajoute au chemin de Python
# pour que le bot démarre aussi bien avec `python bot/main.py` qu'avec `python -m bot.main`.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config  # noqa: E402
from core import DiscordBot  # noqa: E402
from services.pot_server import start_pot_server  # noqa: E402

start_pot_server()  # PO token YouTube (image Docker seulement)

bot = DiscordBot()

bot.run(config.DISCORD_TOKEN)
