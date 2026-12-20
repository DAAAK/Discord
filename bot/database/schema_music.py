"""Historique de la musique : chaque morceau lancé dans le vocal (/history), 200 derniers par serveur."""

MUSIC_SCHEMA = """
CREATE TABLE IF NOT EXISTS MusicHistory (
    Id BIGSERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, Title TEXT NOT NULL, Url TEXT, Artist TEXT,
    Duration INTEGER, RequesterId BIGINT, IsDj BOOLEAN NOT NULL DEFAULT FALSE,
    PlayedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS MusicHistoryGuild ON MusicHistory (GuildId, PlayedAt DESC);
"""
