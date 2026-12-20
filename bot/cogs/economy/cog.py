from discord.ext import commands

from .chest import WildChests
from .daily import DailyCommand
from .expiry import ShopRoleExpiry
from .inventory import InventoryCommand
from .pay import PayCommands
from .reset import EconomyResetCommand
from .shop import ShopCommand
from .wallet import WalletCommands
from .wheel import WheelCommand


class EconomyCog(DailyCommand, WalletCommands, InventoryCommand, PayCommands, EconomyResetCommand, ShopCommand, WheelCommand, WildChests, ShopRoleExpiry,
                 commands.Cog):
    """Monnaie du serveur : /daily, /balance, /richest, /pay, /shop (articles créés sur le site), /roue, /inventory,
    coffres sauvages, /add-coins, /remove-coins et /reset-economy pour les admins. Les jeux et le gacha s'en servent aussi."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.chat_activity: dict[int, tuple[int, float]] = {}  # salon → (serveur, dernier message d'un membre)
        self.next_chest: dict[int, float] = {}  # serveur → heure du prochain coffre sauvage

    async def cog_load(self) -> None:
        self.expire_shop_roles.start()
        self.spawn_chests.start()

    async def cog_unload(self) -> None:
        self.expire_shop_roles.cancel()
        self.spawn_chests.cancel()
