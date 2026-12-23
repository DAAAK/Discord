"""Clips Medal postés (/clip et le site) : pour la limite de clips par membre et par jour.
/quiz-emoji : animes et suites d'emojis déjà sortis sur chaque serveur. /dieu : le dieu de chaque membre.
GachaRanking : copie du classement AniList des 5 000 cartes du gacha (recherche de cartes).
QuestProgress : avancée de chaque membre dans les quêtes du jour (d:2026-12-23) et de la semaine (w:2026-W52).
QuestPicks : les quêtes tirées pour chaque période, gardées telles quelles même si shared/quests.json change."""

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
CREATE TABLE IF NOT EXISTS GodFollowers (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, God TEXT NOT NULL, ChosenAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, UserId)
);
CREATE TABLE IF NOT EXISTS GachaRanking (
    Rank INT PRIMARY KEY, CharacterId BIGINT NOT NULL, Name TEXT NOT NULL, Anime TEXT, Image TEXT, Url TEXT,
    UpdatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS QuestProgress (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, Period TEXT NOT NULL, Quest TEXT NOT NULL,
    Progress INT NOT NULL DEFAULT 0, DoneAt TIMESTAMPTZ, UpdatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, UserId, Period, Quest)
);
CREATE TABLE IF NOT EXISTS QuestPicks (
    GuildId BIGINT NOT NULL, Period TEXT NOT NULL, Quests JSONB NOT NULL, CreatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, Period)
);
"""
