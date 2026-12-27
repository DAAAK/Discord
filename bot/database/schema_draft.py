"""/draft à l'aveugle : stats des persos corrigées, persos retirés ou ajoutés par chaque serveur depuis le site.
Les persos de départ et leurs stats sont dans shared/draft.json ; une ligne ici passe avant le fichier."""

DRAFT_SCHEMA = """
CREATE TABLE IF NOT EXISTS DraftCharacters (
    GuildId BIGINT NOT NULL, CharacterId INTEGER NOT NULL, Name TEXT NOT NULL, Anime TEXT, Image TEXT,
    Stats JSONB NOT NULL DEFAULT '{}'::jsonb, Removed BOOLEAN NOT NULL DEFAULT FALSE,
    UpdatedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(), PRIMARY KEY (GuildId, CharacterId)
);
-- Rareté du gacha (mythic, legendary…) : plus elle est haute, moins le perso tombe
ALTER TABLE DraftCharacters ADD COLUMN IF NOT EXISTS Rarity TEXT;
"""
