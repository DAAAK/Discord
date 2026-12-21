"""Marché gacha : annonce, achat (messages selon le résultat), bouton Acheter, /marche et /top-gacha."""
import asyncio
from types import SimpleNamespace

from cogs.gacha import market_core
from cogs.gacha.market_core import BuyButton, buy, sale_embed
from cogs.gacha.market_view import MarketView, market_embed
from cogs.gacha.rarity import BY_KEY
from cogs.gacha.top import rank

ECONOMY = {"currencyEmoji": "🪙"}
CARD = {"characterid": 62, "name": "Zoro", "anime": "ONE PIECE", "image": None, "rarity": "legendary"}


class Settings:
    def __init__(self, economy=True):
        self.economy = economy

    async def language(self, _guild):
        return "fr"

    async def is_enabled(self, _guild, _module):
        return self.economy

    async def options(self, _guild, _module):
        return ECONOMY


def fake_bot(result, economy=True):
    async def buy_gacha_card(*_args):
        return result

    async def get_balance(*_args):
        return 12
    return SimpleNamespace(guild_settings=Settings(economy),
                           database=SimpleNamespace(buy_gacha_card=buy_gacha_card, get_balance=get_balance))


def run(result, economy=True, channel=None):
    buyer = SimpleNamespace(id=2, mention="<@2>")
    return asyncio.run(buy(fake_bot(result, economy), SimpleNamespace(id=9), buyer, 62, 400, channel))


def test_sale_embed_shows_price_seller_and_rarity():
    embed = sale_embed(CARD, 2000, 1, ECONOMY, "fr")
    assert "Zoro" in embed.title
    assert "2 000 🪙" in embed.description and "<@1>" in embed.description and "ONE PIECE" in embed.description


def test_buy_answers_for_each_case(monkeypatch):
    ok, text = run({"status": "ok"}, economy=False)
    assert not ok and "pas activée" in text
    assert "500 🪙" in run({"status": "price", "price": 500})[1]
    assert "12 🪙" in run({"status": "poor", "price": 500})[1]
    assert run({"status": "gone"}) == (False, "❌ Ce perso n'est plus en vente.")
    assert "/annuler-vente" in run({"status": "own"})[1]

    sent, trios = [], []

    async def check(_bot, member, _channel):
        trios.append(member.id)
    monkeypatch.setattr(market_core, "safe_check_trios", check)

    async def send(text, **_kw):
        sent.append(text)
    ok, text = run({"status": "ok", "seller": 1, "price": 400, "card": CARD}, channel=SimpleNamespace(send=send))
    assert ok and text == f"🛒 <@2> a acheté {BY_KEY['legendary'].emoji} **Zoro** à <@1> pour **400 🪙** !"
    assert sent == [text] and trios == [2]


def test_buy_button_keeps_character_and_price_in_its_id():
    view = BuyButton.view(62, 400)
    button = view.children[0]
    assert button.custom_id == "gacha:buy:62:400"
    assert view.timeout is None


def test_market_pages_of_ten():
    sales = [{**CARD, "characterid": i, "price": 10 * i, "sellerid": 1} for i in range(1, 13)]
    embed = market_embed(sales, 1, ECONOMY, "fr")
    assert embed.description.count("\n") == 1  # 2 ventes sur la 2e page
    assert embed.footer.text == "12 perso(s) en vente • 2/2"
    assert market_embed([], 0, ECONOMY, "fr").description.startswith("Rien en vente")

    async def build():
        return MarketView(sales, ECONOMY, "fr")
    view = asyncio.run(build())
    assert len(view.pick.options) == 10 and view.previous.disabled and not view.next.disabled


def test_ranking_medals():
    assert [rank(i) for i in range(4)] == ["🥇", "🥈", "🥉", "`4.`"]
