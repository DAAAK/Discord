"""Clips Medal postés (/clip et le site) : pour la limite de clips par membre et par jour."""

CLIPS_SCHEMA = """
CREATE TABLE IF NOT EXISTS ClipPosts (
    Id BIGSERIAL PRIMARY KEY, GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, SourceUrl TEXT NOT NULL,
    MessageId BIGINT, PostedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ClipPostsMember ON ClipPosts (GuildId, UserId, PostedAt DESC);
"""
