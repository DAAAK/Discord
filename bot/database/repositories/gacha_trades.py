from database.connection import DatabaseConnection

CARD_COLUMNS = "CharacterId, Name, Anime, Image, Rarity, PopularityRank, Copies, FirstAt"


class GachaTradeRepository(DatabaseConnection):
    """Gacha : retrouver un perso d'une collection, et échanger des persos entre deux membres."""

    async def get_gacha_card(self, guild_id: int, user_id: int, character_id: int) -> dict | None:
        query = f"SELECT {CARD_COLUMNS} FROM GachaCards WHERE GuildId = $1 AND UserId = $2 AND CharacterId = $3"

        async with self._get_pool().acquire() as connection:
            row = await connection.fetchrow(query, guild_id, user_id, character_id)

        return dict(row) if row else None

    async def search_gacha_cards(self, guild_id: int, user_id: int, text: str, limit: int = 25) -> list[dict]:
        """Persos d'un membre dont le nom ou l'anime contient `text` (autocomplétion), les plus rares d'abord."""
        query = f"""
            SELECT {CARD_COLUMNS} FROM GachaCards
            WHERE GuildId = $1 AND UserId = $2 AND (Name ILIKE '%' || $3 || '%' OR Anime ILIKE '%' || $3 || '%')
            ORDER BY PopularityRank LIMIT $4
        """

        async with self._get_pool().acquire() as connection:
            rows = await connection.fetch(query, guild_id, user_id, text, limit)

        return [dict(row) for row in rows]

    async def trade_gacha_cards(self, guild_id: int, giver_id: int, given: int | list[int] | None,
                                taker_id: int, taken: int | list[int] | None, coins: int = 0) -> bool:
        """`giver` donne ses persos `given` (un ID, une liste, ou None) et `coins` pièces à `taker`, qui donne
        `taken` en retour (None ou [] : cadeau). Tout ou rien : False si l'un d'eux n'est plus chez son
        propriétaire, ou si `giver` n'a plus assez de pièces au moment d'accepter."""
        moves = [(giver_id, character, taker_id) for character in _ids(given)] + \
            [(taker_id, character, giver_id) for character in _ids(taken)]

        async with self._get_pool().acquire() as connection:
            try:
                async with connection.transaction():  # une exception annule tout ce qui a été fait
                    for owner, character, receiver in moves:
                        row = await connection.fetchrow(
                            f"SELECT {CARD_COLUMNS} FROM GachaCards WHERE GuildId = $1 AND UserId = $2 "
                            "AND CharacterId = $3 FOR UPDATE",
                            guild_id, owner, character,
                        )
                        if row is None:
                            raise _Cancel()
                        await _move(connection, guild_id, owner, receiver, row)
                    if coins and not await _pay(connection, guild_id, giver_id, taker_id, coins):
                        raise _Cancel()
            except _Cancel:
                return False

        return True


def _ids(cards: int | list[int] | None) -> list[int]:
    return [cards] if isinstance(cards, int) else list(dict.fromkeys(cards or []))


class _Cancel(Exception):
    """Annule la transaction : un des persos n'est plus là."""


async def _pay(connection, guild_id: int, payer: int, receiver: int, coins: int) -> bool:
    if await connection.fetchval(
        "UPDATE Wallets SET Balance = Balance - $3 WHERE GuildId = $1 AND UserId = $2 AND Balance >= $3 "
        "RETURNING Balance", guild_id, payer, coins,
    ) is None:
        return False
    await connection.execute(
        "INSERT INTO Wallets (GuildId, UserId, Balance) VALUES ($1, $2, $3) "
        "ON CONFLICT (GuildId, UserId) DO UPDATE SET Balance = Wallets.Balance + EXCLUDED.Balance",
        guild_id, receiver, coins,
    )
    return True


async def _move(connection, guild_id: int, owner: int, receiver: int, row) -> None:
    if row["copies"] > 1:
        await connection.execute(
            "UPDATE GachaCards SET Copies = Copies - 1 WHERE GuildId = $1 AND UserId = $2 AND CharacterId = $3",
            guild_id, owner, row["characterid"],
        )
    else:
        await connection.execute(
            "DELETE FROM GachaCards WHERE GuildId = $1 AND UserId = $2 AND CharacterId = $3",
            guild_id, owner, row["characterid"],
        )

    await connection.execute(
        """INSERT INTO GachaCards (GuildId, UserId, CharacterId, Name, Anime, Image, Rarity, PopularityRank)
           VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
           ON CONFLICT (GuildId, UserId, CharacterId) DO UPDATE SET Copies = GachaCards.Copies + 1""",
        guild_id, receiver, row["characterid"], row["name"], row["anime"], row["image"], row["rarity"],
        row["popularityrank"],
    )
