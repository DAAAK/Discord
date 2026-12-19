"""Tables ajoutées après coup (schema.py approche de la limite de 100 lignes)."""

EXTRA_SCHEMA = """
-- Activité du serveur, heure par heure (des compteurs seulement, aucun contenu de message)
CREATE TABLE IF NOT EXISTS ServerActivity (
    GuildId BIGINT NOT NULL, Bucket TIMESTAMPTZ NOT NULL,
    Messages INTEGER NOT NULL DEFAULT 0, VoiceMinutes INTEGER NOT NULL DEFAULT 0,
    Joins INTEGER NOT NULL DEFAULT 0, Leaves INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (GuildId, Bucket)
);
-- Quiz perso (/quiz-perso) : bonnes réponses de chaque membre
CREATE TABLE IF NOT EXISTS QuizWins (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Wins INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (GuildId, UserId)
);
-- Économie : solde de chaque membre, /daily (série de jours) et gains des jeux du jour (plafond)
CREATE TABLE IF NOT EXISTS Wallets (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Balance BIGINT NOT NULL DEFAULT 0 CHECK (Balance >= 0),
    LastDaily TIMESTAMPTZ, Streak INTEGER NOT NULL DEFAULT 0,
    GameDay DATE, GameEarned INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (GuildId, UserId)
);
-- Boutique du serveur (articles créés sur le site) et achats (rôles temporaires à retirer)
CREATE TABLE IF NOT EXISTS ShopItems (
    Id SERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, Name TEXT NOT NULL, Description TEXT NOT NULL DEFAULT '',
    Price INTEGER NOT NULL CHECK (Price > 0), RoleId BIGINT, DurationHours INTEGER, Stock INTEGER,
    Enabled BOOLEAN NOT NULL DEFAULT TRUE, CreatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ShopItemsGuild ON ShopItems (GuildId);
CREATE TABLE IF NOT EXISTS ShopPurchases (
    Id BIGSERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, ItemId INTEGER,
    ItemName TEXT NOT NULL, Price INTEGER NOT NULL, RoleId BIGINT, ExpiresAt TIMESTAMPTZ,
    Ended BOOLEAN NOT NULL DEFAULT FALSE, CreatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ShopPurchasesExpiry ON ShopPurchases (ExpiresAt) WHERE NOT Ended AND ExpiresAt IS NOT NULL;
"""
