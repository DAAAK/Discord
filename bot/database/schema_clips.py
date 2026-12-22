"""Clips Medal postés (/clip et le site) : pour la limite de clips par membre et par jour.
/quiz-emoji : animes et suites d'emojis déjà sortis sur chaque serveur."""

CLIPS_SCHEMA = """
CREATE TABLE IF NOT EXISTS ClipPosts (
    Id BIGSERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, SourceUrl TEXT NOT NULL,
    MessageId BIGINT, PostedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ClipPostsMember ON ClipPosts (GuildId, UserId, PostedAt DESC);
CREATE TABLE IF NOT EXISTS EmojiQuizHistory (
    GuildId BIGINT NOT NULL, Title TEXT NOT NULL, Emojis TEXT NOT NULL, ShownAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, Title, Emojis)
);
"""
