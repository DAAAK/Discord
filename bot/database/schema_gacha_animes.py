"""Gacha par anime : l'affiche et le trio légendaire de chaque anime (AniList, mis en cache) et les
trios déjà récompensés (une fois par membre et par anime)."""

GACHA_ANIME_SCHEMA = """
CREATE TABLE IF NOT EXISTS GachaAnimes (
    Anime TEXT PRIMARY KEY, Cover TEXT, Trio JSONB NOT NULL DEFAULT '[]'::jsonb,
    UpdatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS GachaTrios (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Anime TEXT NOT NULL,
    At TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY (GuildId, UserId, Anime)
);
CREATE INDEX IF NOT EXISTS GachaCardsAnime ON GachaCards (GuildId, Anime);
"""
