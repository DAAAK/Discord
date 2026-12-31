"""Gacha par anime : l'affiche et le trio légendaire de chaque anime (AniList, mis en cache) et les
trios déjà récompensés (une fois par membre et par anime), les paliers de collection atteints."""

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
-- Persos verrouillés (🔒 sous /collection) : plus proposés à la fusion ; un échange ou une vente les déverrouille
ALTER TABLE GachaCards ADD COLUMN IF NOT EXISTS Locked BOOLEAN NOT NULL DEFAULT FALSE;
-- Paliers de collection par anime déjà atteints (bronze, silver, gold, diamond) : la prime n'est versée qu'une fois
CREATE TABLE IF NOT EXISTS GachaAnimeTiers (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Anime TEXT NOT NULL, Tier TEXT NOT NULL,
    At TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY (GuildId, UserId, Anime, Tier)
);
CREATE INDEX IF NOT EXISTS GachaRankingAnime ON GachaRanking (LOWER(Anime));
"""
