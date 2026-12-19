from discord.ext import commands

from .daily import DailyCommand
from .expiry import ShopRoleExpiry
from .pay import PayCommands
from .shop import ShopCommand
from .wallet import WalletCommands


class EconomyCog(DailyCommand, WalletCommands, PayCommands, ShopCommand, ShopRoleExpiry, commands.Cog):
    """Monnaie du serveur : /daily, /balance, /richest, /pay, /shop (articles créés sur le site),
    /add-coins et /remove-coins pour les admins. Les jeux et le gacha s'en servent aussi (mises, gains)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        self.expire_shop_roles.start()

    async def cog_unload(self) -> None:
        self.expire_shop_roles.cancel()
