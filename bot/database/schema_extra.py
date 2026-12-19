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
"""
