"""Marché du gacha : persos mis en vente à prix fixe (/vendre et le site), un seul prix par perso.
Une vente n'est valable que tant que le vendeur a encore le perso (sinon elle est effacée)."""

GACHA_MARKET_SCHEMA = """
CREATE TABLE IF NOT EXISTS GachaMarket (
    GuildId BIGINT NOT NULL, CharacterId INTEGER NOT NULL, SellerId BIGINT NOT NULL,
    Price INTEGER NOT NULL CHECK (Price > 0), ListedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (GuildId, CharacterId)
);
"""
