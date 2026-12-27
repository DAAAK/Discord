"""Tables ajoutées après coup (schema.py approche de la limite de 100 lignes)."""
from database.schema_clips import CLIPS_SCHEMA
from database.schema_draft import DRAFT_SCHEMA
from database.schema_gacha import GACHA_SCHEMA
from database.schema_gacha_animes import GACHA_ANIME_SCHEMA
from database.schema_gacha_market import GACHA_MARKET_SCHEMA
from database.schema_music import MUSIC_SCHEMA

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
-- Types d'articles : xp_boost (Amount = multiplicateur en %, durée),
-- xp_pack (Amount = XP), gacha (Rarity = rareté minimum), streak_shield, color, crime
ALTER TABLE ShopItems ADD COLUMN IF NOT EXISTS Kind TEXT NOT NULL DEFAULT 'role';
ALTER TABLE ShopItems ADD COLUMN IF NOT EXISTS Amount INTEGER;
ALTER TABLE ShopItems ADD COLUMN IF NOT EXISTS Rarity TEXT;
UPDATE ShopItems SET Kind = 'custom' WHERE Kind = 'role' AND RoleId IS NULL;
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS Shields INTEGER NOT NULL DEFAULT 0;
-- Boost d'XP acheté à la boutique (XP des messages multipliée jusqu'à ExpiresAt)
CREATE TABLE IF NOT EXISTS XPBoosts (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Multiplier INTEGER NOT NULL, ExpiresAt TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (GuildId, UserId)
);
-- Personnalisation achetée : rôle de couleur personnel, crime de l'affiche WANTED (/profile)
CREATE TABLE IF NOT EXISTS MemberPerks (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, ColorRoleId BIGINT, Crime TEXT,
    PRIMARY KEY (GuildId, UserId)
);
-- Autres articles : coffre mystère, pack de tirages (Amount = tirages), boost de pièces (Amount = %, durée),
-- /daily doublé (Amount = nombre de /daily), badge (Emoji), affiche WANTED dorée
ALTER TABLE ShopItems ADD COLUMN IF NOT EXISTS Emoji TEXT;
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS DoubleDailies INTEGER NOT NULL DEFAULT 0;
ALTER TABLE MemberPerks ADD COLUMN IF NOT EXISTS GoldPoster BOOLEAN NOT NULL DEFAULT FALSE;
CREATE TABLE IF NOT EXISTS CoinBoosts (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Multiplier INTEGER NOT NULL, ExpiresAt TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (GuildId, UserId)
);
CREATE TABLE IF NOT EXISTS MemberBadges (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, ItemId INTEGER NOT NULL, Emoji TEXT NOT NULL, Name TEXT NOT NULL,
    CreatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, UserId, ItemId)
);
-- XP gagnée dans les jeux aujourd'hui (plafond par jour : gameXpDailyCap)
CREATE TABLE IF NOT EXISTS GameXp (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Day DATE NOT NULL, Earned INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (GuildId, UserId)
);
-- « Victoire à un jeu » (gameWin) séparé par jeu : la valeur déjà choisie passe au pendu et au pierre-feuille-ciseaux
UPDATE GuildSettings SET Options = jsonb_set(Options, '{economy}', (Options -> 'economy') - 'gameWin' || jsonb_build_object(
    'hangmanWin', Options -> 'economy' -> 'gameWin', 'rpsWin', Options -> 'economy' -> 'gameWin'))
WHERE Options -> 'economy' ? 'gameWin';
-- Rôle et récompense gérée par un admin retirés de la boutique (les rôles temporaires déjà vendus expirent quand même)
DELETE FROM ShopItems WHERE Kind IN ('role', 'custom');
-- /roue (un tour gratuit toutes les 20 h, tours achetés en réserve) et « Double ou rien » (prochains gains doublés)
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS LastSpin TIMESTAMPTZ;
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS Spins INTEGER NOT NULL DEFAULT 0;
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS DoubleWins INTEGER NOT NULL DEFAULT 0;
-- /inventory : historique de ce que le membre a reçu (boutique, cadeau, roue, coffre sauvage), 30 derniers gardés
CREATE TABLE IF NOT EXISTS RewardLog (
    Id BIGSERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Source TEXT NOT NULL,
    Text TEXT NOT NULL, CreatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS RewardLogMember ON RewardLog (GuildId, UserId, CreatedAt DESC);
-- Lancers /gacha gratuits gagnés à la roue (utilisés par /gacha quand le délai n'est pas fini)
ALTER TABLE Wallets ADD COLUMN IF NOT EXISTS GachaTickets INTEGER NOT NULL DEFAULT 0;
"""
EXTRA_SCHEMA += GACHA_SCHEMA + MUSIC_SCHEMA  # gacha exclusif (après RewardLog : remboursements), /history
EXTRA_SCHEMA += CLIPS_SCHEMA  # clips Medal postés (limite par jour), historique du /quiz-emoji
EXTRA_SCHEMA += GACHA_ANIME_SCHEMA + GACHA_MARKET_SCHEMA  # collections par anime, trio, marché (/vendre, /marche)
EXTRA_SCHEMA += DRAFT_SCHEMA  # /draft : stats des persos modifiées sur le site
