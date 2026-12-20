# Image du bot Discord. À construire depuis la RACINE du repo (le bot lit shared/modules.json) :
#   docker build -f bot/Dockerfile -t discord-bot .
FROM python:3.12-slim

# ffmpeg : lecture audio du module Musique
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Deno : yt-dlp en a besoin pour résoudre les défis JavaScript de YouTube. Sans lui, même avec
# des cookies, YouTube répond « Sign in to confirm you're not a bot ».
COPY --from=denoland/deno:bin-2.9.9 /deno /usr/local/bin/deno

# Serveur de « PO token » YouTube (plugin bgutil, voir services/pot_server.py) : repris de son image
# officielle (variante Deno), lancé par le bot sur 127.0.0.1:4416. Même version que dans requirements.txt.
COPY --from=brainicism/bgutil-ytdlp-pot-provider:2.0.2-deno /app /opt/bgutil

WORKDIR /app
COPY bot/requirements.txt bot/requirements.txt
RUN pip install --no-cache-dir -r bot/requirements.txt

COPY shared shared
COPY bot bot

ENV PYTHONUNBUFFERED=1 \
    FFMPEG_PATH=ffmpeg

CMD ["python", "bot/main.py"]
