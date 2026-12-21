"""Gacha exclusif : un perso n'appartient qu'à un seul membre par serveur.

Passage à l'exclusivité (rejoué à chaque démarrage, sans effet une fois fait ; tout dans la même
transaction) : pour chaque perso, celui qui l'a eu en premier le garde ; les autres le perdent, et
chaque exemplaire perdu (doublons compris) est remboursé en pièces selon sa rareté."""

# Pièces rendues par exemplaire perdu
REFUND = {"mythic": 1000, "legendary": 400, "epic": 150, "rare": 60, "common": 20}
_PRICE = "CASE Rarity " + " ".join(f"WHEN '{key}' THEN {coins}" for key, coins in REFUND.items()) + " ELSE 20 END"

GACHA_SCHEMA = f"""
-- Plusieurs tirages par période : LastRollAt = début de la période (1er tirage), Used = tirages déjà faits
ALTER TABLE GachaRolls ADD COLUMN IF NOT EXISTS Used INTEGER NOT NULL DEFAULT 1;
-- Délai entre deux claims de chaque membre (bouton « Claim » sous /gacha)
CREATE TABLE IF NOT EXISTS GachaClaims (
    GuildId BIGINT NOT NULL, UserId BIGINT NOT NULL, LastClaimAt TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (GuildId, UserId)
);
CREATE TEMP TABLE IF NOT EXISTS GachaLost ON COMMIT DROP AS
    SELECT GuildId, UserId, CharacterId, Name, Rarity,
           CASE WHEN n > 1 THEN Copies ELSE Copies - 1 END AS Lost, n > 1 AS Gone
    FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY GuildId, CharacterId ORDER BY FirstAt, UserId) AS n
          FROM GachaCards) cards
    WHERE n > 1 OR Copies > 1;
INSERT INTO Wallets (GuildId, UserId, Balance)
    SELECT GuildId, UserId, SUM(Lost * {_PRICE}) FROM GachaLost GROUP BY GuildId, UserId
    ON CONFLICT (GuildId, UserId) DO UPDATE SET Balance = Wallets.Balance + EXCLUDED.Balance;
INSERT INTO RewardLog (GuildId, UserId, Source, Text)
    SELECT GuildId, UserId, 'gacha', Name || ' : ' || Lost || ' × ' || ({_PRICE}) || ' pièces (gacha exclusif)'
    FROM GachaLost;
DELETE FROM GachaCards g USING GachaLost l
    WHERE l.Gone AND g.GuildId = l.GuildId AND g.UserId = l.UserId AND g.CharacterId = l.CharacterId;
UPDATE GachaCards SET Copies = 1 WHERE Copies > 1;
DROP TABLE GachaLost;
CREATE UNIQUE INDEX IF NOT EXISTS GachaCardsOneOwner ON GachaCards (GuildId, CharacterId);
"""
