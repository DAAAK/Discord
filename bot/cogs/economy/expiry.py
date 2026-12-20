import discord
from discord.ext import tasks


class ShopRoleExpiry:
    """Retire les rôles temporaires achetés à la boutique (avant le retrait des rôles) quand leur durée est passée."""

    @tasks.loop(minutes=1)
    async def expire_shop_roles(self) -> None:
        try:
            for purchase in await self.bot.database.expired_shop_roles():
                await self._expire(purchase)
        except Exception as error:  # la boucle continue à la minute suivante
            print(f"⚠️ Boutique : retrait des rôles temporaires en erreur ({error})")

    async def _expire(self, purchase: dict) -> None:
        guild = self.bot.get_guild(purchase["guildid"])
        member = guild.get_member(purchase["userid"]) if guild else None
        role = guild.get_role(purchase["roleid"]) if guild else None

        if member is not None and role is not None and role in member.roles:
            try:
                await member.remove_roles(role, reason="Boutique : durée du rôle terminée")
            except discord.Forbidden:  # rôle passé au-dessus de celui du bot : on ne peut rien y faire
                print(f"⚠️ Boutique : pas le droit de retirer le rôle {role} à {member}")
            except discord.HTTPException as error:
                print(f"⚠️ Boutique : rôle {role} impossible à retirer à {member} ({error})")
                return  # erreur passagère de Discord : on réessaiera à la minute suivante
        # Bot retiré du serveur, membre parti ou rôle supprimé : plus rien à retirer
        await self.bot.database.end_shop_purchase(purchase["id"])

    @expire_shop_roles.before_loop
    async def _wait_until_ready(self) -> None:
        await self.bot.wait_until_ready()
