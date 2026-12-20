"""Économie : solde, /daily et série, plafond des jeux, boutique, échanges avec pièces (base JETABLE)."""
import asyncio
import os
from datetime import datetime

import pytest

from database import Database
from database.repositories.shop import ShopError

URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")
G = 881


async def _fresh_database() -> Database:
    db = Database(URL)
    await db.connect()
    async with db.pool.acquire() as connection:
        await connection.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    await db.prepare_schema(None)
    return db


def run(scenario):
    async def wrapper():
        db = await _fresh_database()
        try:
            await scenario(db)
        finally:
            await db.disconnect()
    asyncio.run(wrapper())


async def _set_last_daily(db, user: int, hours_ago: int) -> None:
    async with db.pool.acquire() as connection:
        await connection.execute(
            "UPDATE Wallets SET LastDaily = NOW() - make_interval(hours => $3) WHERE GuildId = $1 AND UserId = $2",
            G, user, hours_ago,
        )


def test_balance_never_goes_negative_and_transfer_is_all_or_nothing():
    async def scenario(db):
        assert await db.get_balance(G, 1) == 0
        assert await db.add_coins(G, 1, 100) == 100
        assert await db.take_coins(G, 1, 150) is None  # pas assez : rien ne bouge
        assert await db.take_coins(G, 1, 40) == 60
        assert await db.transfer_coins(G, 1, 2, 100) is None
        assert await db.transfer_coins(G, 1, 2, 60) == 0
        assert (await db.get_balance(G, 1), await db.get_balance(G, 2)) == (0, 60)
    run(scenario)


def test_daily_once_then_streak_grows_or_resets():
    async def scenario(db):
        assert await db.claim_daily(G, 1, 100, 20, 3) == (100, 1, 100, False, False)
        assert isinstance(await db.claim_daily(G, 1, 100, 20, 3), datetime)  # déjà pris

        await _set_last_daily(db, 1, 21)  # le lendemain : série de 2
        assert await db.claim_daily(G, 1, 100, 20, 3) == (120, 2, 220, False, False)
        for expected_streak in (3, 4):  # bonus plafonné à 3 jours de série
            await _set_last_daily(db, 1, 25)
            assert await db.claim_daily(G, 1, 100, 20, 3) == (140, expected_streak, 220 + 140 * (expected_streak - 2), False, False)

        await _set_last_daily(db, 1, 60)  # plus de 48 h : la série repart à 1
        gained, streak, *_ = await db.claim_daily(G, 1, 100, 20, 3)
        assert (gained, streak) == (100, 1)
    run(scenario)


def test_game_coins_stop_at_the_daily_cap():
    async def scenario(db):
        assert [await db.earn_game_coins(G, 1, 40, 100) for _ in range(4)] == [40, 40, 20, 0]
        assert await db.get_balance(G, 1) == 100
        assert await db.earn_game_coins(G, 1, 40, 0) == 40  # 0 : pas de plafond
        async with db.pool.acquire() as connection:  # le lendemain, le compteur repart de 0
            await connection.execute("UPDATE Wallets SET GameDay = CURRENT_DATE - 1 WHERE GuildId = $1", G)
        assert await db.earn_game_coins(G, 1, 40, 100) == 40

        wallet = await db.get_wallet(G, 1)
        assert wallet["balance"] == 180 and wallet["rank"] == 1
        assert await db.get_richest(G) == [(1, 180)]
    run(scenario)


async def _item(db, price, role=None, hours=None, stock=None) -> int:
    async with db.pool.acquire() as connection:
        return await connection.fetchval(
            "INSERT INTO ShopItems (GuildId, Name, Price, RoleId, DurationHours, Stock, Kind) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING Id",
            G, f"Article {price}", price, role, hours, stock, "role" if role else "custom",
        )


def test_shop_purchase_stock_funds_refund_and_expiry():
    async def scenario(db):
        vip = await _item(db, 100, role=55, hours=2, stock=1)
        await _item(db, 300)
        assert [item["price"] for item in await db.get_shop_items(G)] == [100, 300]

        with pytest.raises(ShopError) as error:
            await db.buy_shop_item(G, 1, vip)
        assert error.value.reason == "funds"

        await db.add_coins(G, 1, 250)
        item, balance, purchase = await db.buy_shop_item(G, 1, vip)
        assert (item["price"], balance) == (100, 150)
        with pytest.raises(ShopError) as error:
            await db.buy_shop_item(G, 1, vip)
        assert error.value.reason == "stock"

        await db.refund_shop_purchase(purchase)  # rôle impossible à donner
        await db.refund_shop_purchase(purchase)  # deux fois : un seul remboursement
        assert await db.get_balance(G, 1) == 250
        _, _, purchase = await db.buy_shop_item(G, 1, vip)  # de nouveau en stock

        assert await db.expired_shop_roles() == []
        async with db.pool.acquire() as connection:
            # ancien rôle temporaire (vendu avant le retrait des rôles de la boutique) : toujours retiré
            await connection.execute("UPDATE ShopPurchases SET RoleId = 55, ExpiresAt = NOW() - INTERVAL '1 minute'")
        assert [p["id"] for p in await db.expired_shop_roles()] == [purchase]
        await db.end_shop_purchase(purchase)
        assert await db.expired_shop_roles() == []
    run(scenario)


def test_trade_with_coins_is_cancelled_without_enough_coins():
    async def scenario(db):
        await db.claim_gacha_card(G, 2, {"id": 7, "name": "Luffy", "anime": "OP", "image": None, "rarity": "rare",
                                       "rank": 1200})
        await db.add_coins(G, 1, 50)
        assert await db.trade_gacha_cards(G, 1, None, 2, 7, 80) is False  # pas assez : le perso reste
        assert [c["characterid"] for c in await db.get_gacha_collection(G, 2)] == [7]

        assert await db.trade_gacha_cards(G, 1, None, 2, 7, 50) is True  # Luffy acheté 50 pièces
        assert [c["characterid"] for c in await db.get_gacha_collection(G, 1)] == [7]
        assert (await db.get_balance(G, 1), await db.get_balance(G, 2)) == (0, 50)
    run(scenario)


def test_streak_shield_saves_one_missed_day_only():
    async def scenario(db):
        await db.claim_daily(G, 1, 100, 10, 7)
        assert await db.add_streak_shield(G, 1) == 1
        await _set_last_daily(db, 1, 60)  # un jour oublié : le bouclier sauve la série
        assert await db.claim_daily(G, 1, 100, 10, 7) == (110, 2, 210, True, False)
        assert (await db.get_wallet(G, 1))["shields"] == 0

        await db.add_streak_shield(G, 1)
        await _set_last_daily(db, 1, 80)  # plus d'un jour oublié : série perdue, bouclier gardé
        assert (await db.claim_daily(G, 1, 100, 10, 7))[1:] == (1, 310, False, False)
        assert (await db.get_wallet(G, 1))["shields"] == 1
    run(scenario)


def test_xp_boost_is_extended_and_perks_are_saved():
    async def scenario(db):
        assert await db.get_xp_multiplier(G, 1) == 100
        first = await db.add_xp_boost(G, 1, 200, 2)
        second = await db.add_xp_boost(G, 1, 150, 2)  # prolongé, le ×2 est gardé
        assert (second - first).total_seconds() > 7000
        assert await db.get_xp_multiplier(G, 1) == 200
        async with db.pool.acquire() as connection:
            await connection.execute("UPDATE XPBoosts SET ExpiresAt = NOW() - INTERVAL '1 minute'")
        assert await db.get_xp_multiplier(G, 1) == 100

        assert await db.get_perks(G, 1) == {"colorroleid": None, "crime": None, "goldposter": False}
        await db.set_color_role(G, 1, 77)
        await db.set_crime(G, 1, "vol de cookies")
        assert await db.get_perks(G, 1) == {"colorroleid": 77, "crime": "vol de cookies", "goldposter": False}
        await db.set_crime(G, 1, None)
        assert (await db.get_perks(G, 1))["crime"] is None

        boost = await _item(db, 300)  # un boost acheté n'est pas un rôle temporaire à retirer
        async with db.pool.acquire() as connection:
            await connection.execute("UPDATE ShopItems SET Kind = 'xp_boost', Amount = 200, DurationHours = 1 "
                                     "WHERE Id = $1", boost)
        await db.add_coins(G, 1, 300)
        item, _, _ = await db.buy_shop_item(G, 1, boost)
        assert (item["kind"], item["amount"]) == ("xp_boost", 200)
        async with db.pool.acquire() as connection:
            assert await connection.fetchval("SELECT ExpiresAt FROM ShopPurchases") is None
    run(scenario)


def test_doubled_dailies_coin_boost_badges_and_golden_poster():
    async def scenario(db):
        assert await db.add_double_dailies(G, 1, 2) == 2
        assert await db.claim_daily(G, 1, 100, 0, 1) == (200, 1, 200, False, True)
        assert (await db.get_wallet(G, 1))["doubledailies"] == 1

        assert await db.get_coin_multiplier(G, 1) == 100
        await db.add_coin_boost(G, 1, 200, 3)
        assert await db.get_coin_multiplier(G, 1) == 200

        assert await db.add_badge(G, 1, 5, "👑", "Roi") is True
        assert await db.add_badge(G, 1, 5, "👑", "Roi") is False  # une seule fois
        await db.add_badge(G, 1, 6, "🐉", "Dragon")
        assert [b["emoji"] for b in await db.get_badges(G, 1)] == ["👑", "🐉"]

        assert (await db.get_perks(G, 1))["goldposter"] is False
        await db.set_crime(G, 1, "vol de cookies")
        await db.set_gold_poster(G, 1)
        assert await db.get_perks(G, 1) == {"colorroleid": None, "crime": "vol de cookies", "goldposter": True}
    run(scenario)


def test_game_xp_is_capped_per_day():
    async def scenario(db):
        assert await db.cap_game_xp(G, 1, 300, 500) == 300
        assert await db.cap_game_xp(G, 1, 300, 500) == 200  # plafond du jour atteint
        assert await db.cap_game_xp(G, 1, 50, 500) == 0
        assert await db.cap_game_xp(G, 2, 50, 500) == 50  # chaque membre a son plafond
        assert await db.cap_game_xp(G, 1, 999, 0) == 999  # 0 = sans plafond
        async with db.pool.acquire() as connection:  # le lendemain : on repart de zéro
            await connection.execute("UPDATE GameXp SET Day = CURRENT_DATE - 1 WHERE UserId = 1")
        assert await db.cap_game_xp(G, 1, 300, 500) == 300
    run(scenario)


def test_wheel_spins_and_double_wins():
    async def scenario(db):
        assert await db.take_spin(G, 1) == (True, 0)  # tour gratuit du jour
        assert isinstance(await db.take_spin(G, 1), datetime)  # plus de tour : heure du prochain
        assert await db.add_spins(G, 1, 2) == 2
        assert await db.take_spin(G, 1) == (False, 1)  # tour acheté
        async with db.pool.acquire() as connection:
            await connection.execute("UPDATE Wallets SET LastSpin = NOW() - INTERVAL '21 hours'")
        assert await db.take_spin(G, 1) == (True, 1)  # le gratuit passe avant les achetés

        assert await db.use_double_win(G, 1) is False
        assert await db.add_double_wins(G, 1, 1) == 1
        assert await db.use_double_win(G, 1) is True and await db.use_double_win(G, 1) is False
        wallet = await db.get_wallet(G, 1)
        assert (wallet["spins"], wallet["doublewins"]) == (1, 0)
    run(scenario)


def test_old_role_and_custom_items_are_removed():
    async def scenario(db):
        await _item(db, 100, role=55)
        await _item(db, 200)
        await db.prepare_schema(None)  # la migration retire les rôles et récompenses gérées par un admin
        assert await db.get_shop_items(G) == []
    run(scenario)


def test_inventory_history_keeps_the_last_30_and_lists_boosts():
    async def scenario(db):
        for number in range(35):
            await db.log_reward(G, 1, "wheel", f"lot {number}")
        await db.log_reward(G, 2, "shop", "autre membre")
        rewards = await db.get_rewards(G, 1, limit=50)
        assert len(rewards) == 30 and rewards[0]["text"] == "lot 34" and rewards[0]["source"] == "wheel"
        assert await db.get_boosts(G, 1) == {"xp": None, "coins": None}
        await db.add_coin_boost(G, 1, 200, 1)
        boosts = await db.get_boosts(G, 1)
        assert boosts["xp"] is None and boosts["coins"][0] == 200
    run(scenario)


def test_gacha_tickets_and_economy_reset():
    async def scenario(db):
        assert await db.use_gacha_ticket(G, 1) is None
        assert await db.add_gacha_tickets(G, 1, 2) == 2
        assert await db.use_gacha_ticket(G, 1) == 1
        assert (await db.get_wallet(G, 1))["gachatickets"] == 1

        await db.add_coins(G, 1, 500)
        await db.add_spins(G, 1, 3)
        await db.add_coin_boost(G, 1, 200, 5)
        await db.log_reward(G, 1, "wheel", "lot")
        await db.set_crime(G, 1, "vol de cookies")
        await db.add_coins(G, 2, 70)
        await db.add_coins(G + 1, 1, 40)  # autre serveur : jamais touché

        assert await db.reset_economy(G, 1) == 1
        wallet = await db.get_wallet(G, 1)
        assert (wallet["balance"], wallet["spins"], wallet["gachatickets"]) == (0, 0, 0)
        assert await db.get_boosts(G, 1) == {"xp": None, "coins": None} and await db.get_rewards(G, 1) == []
        assert (await db.get_perks(G, 1))["crime"] == "vol de cookies"  # la personnalisation reste
        assert await db.get_balance(G, 2) == 70
        assert await db.reset_economy(G, 1) == 0  # plus rien

        assert await db.reset_economy(G) == 1  # tout le serveur : le membre 2
        assert await db.get_balance(G, 2) == 0 and await db.get_balance(G + 1, 1) == 40
    run(scenario)
