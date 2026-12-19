# Image du bot Discord. À construire depuis la RACINE du repo (le bot lit shared/modules.json) :
#   docker build -f bot/Dockerfile -t discord-bot .
FROM python:3.12-slim

# ffmpeg : lecture audio du module Musique
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY bot/requirements.txt bot/requirements.txt
RUN pip install --no-cache-dir -r bot/requirements.txt

COPY shared shared
COPY bot bot

ENV PYTHONUNBUFFERED=1 \
    FFMPEG_PATH=ffmpeg

CMD ["python", "bot/main.py"]
