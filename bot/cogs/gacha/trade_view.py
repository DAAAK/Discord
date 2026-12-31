"""Proposition d'échange (autant de persos que voulu de chaque côté, et des pièces) : le membre visé accepte ou
refuse (5 minutes), l'auteur peut annuler. Tout est échangé d'un coup, ou rien si un perso n'est plus là."""
import discord

from services.i18n import t
from services.quests import track

from .rarity import BY_KEY
from .trio import safe_check_trios


FIELD_MAX = 1000  # un champ d'embed : 1 024 caractères au plus


def card_line(card: dict, language: str) -> str:
    return f"{BY_KEY[card['rarity']].emoji} **{card['name']}** — {card['anime'] or '?'}"


def cards_text(cards: list[dict], language: str, coins_text: str | None = None) -> str:
    """Les persos d'un côté (« … et N autres » s'ils ne tiennent pas), puis les pièces ; rien : un cadeau."""
    lines, shown = [], 0
    for card in cards:
        line = card_line(card, language)
        if sum(len(text) + 1 for text in lines) + len(line) > FIELD_MAX - 60:
            break
        lines.append(line)
        shown += 1
    if shown < len(cards):
        lines.append(t(language, "gacha.trade_more", count=len(cards) - shown))
    lines += [f"💰 **{coins_text}**"] if coins_text else []
    return "\n".join(lines) or t(language, "gacha.trade_nothing")


class TradeView(discord.ui.View):

    def __init__(self, bot, guild_id: int, proposer: discord.Member, target: discord.Member,
                 given: list[dict], taken: list[dict], language: str, coins_text: str | None = None,
                 coins: int = 0):
        super().__init__(timeout=300)
        self.bot, self.guild_id, self.language = bot, guild_id, language
        self.proposer, self.target, self.given, self.taken = proposer, target, given, taken
        self.coins, self.coins_text = coins, coins_text  # pièces données en plus par l'auteur
        self.message: discord.Message | None = None

    def embed(self, status: str | None = None, color: int = 0x5865F2) -> discord.Embed:
        embed = discord.Embed(title=t(self.language, "gacha.trade_title"), color=color)
        embed.add_field(name=t(self.language, "gacha.trade_gives", name=self.proposer.display_name),
                        value=cards_text(self.given, self.language, self.coins_text if self.coins else None),
                        inline=False)
        embed.add_field(name=t(self.language, "gacha.trade_gives", name=self.target.display_name),
                        value=cards_text(self.taken, self.language), inline=False)
        if status:
            embed.add_field(name="\u200b", value=status, inline=False)
        return embed

    async def _close(self, interaction: discord.Interaction, status: str, color: int) -> None:
        self.stop()
        await interaction.response.edit_message(content=None, embed=self.embed(status, color), view=None)

    @discord.ui.button(emoji="✅", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        if interaction.user.id != self.target.id:
            await interaction.response.send_message(t(self.language, "gacha.trade_not_you"), ephemeral=True)
            return

        done = await self.bot.database.trade_gacha_cards(
            self.guild_id, self.proposer.id, [card["characterid"] for card in self.given], self.target.id,
            [card["characterid"] for card in self.taken], self.coins,
        )
        if done:
            await self._close(interaction, t(self.language, "gacha.trade_done"), 0x2ECC71)
            for member in (self.proposer, self.target):  # l'échange peut compléter un trio
                await safe_check_trios(self.bot, member, interaction.channel)
                await track(self.bot, self.guild_id, member.id, "trade", 1, interaction.channel)
        else:
            await self._close(interaction, t(self.language, "gacha.trade_failed"), 0xE74C3C)

    @discord.ui.button(emoji="✖️", style=discord.ButtonStyle.danger)
    async def refuse(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        if interaction.user.id == self.target.id:
            await self._close(interaction, t(self.language, "gacha.trade_refused"), 0x95A5A6)
        elif interaction.user.id == self.proposer.id:
            await self._close(interaction, t(self.language, "gacha.trade_cancelled"), 0x95A5A6)
        else:
            await interaction.response.send_message(t(self.language, "gacha.trade_not_you"), ephemeral=True)

    async def on_timeout(self) -> None:
        if self.message is not None:
            try:
                await self.message.edit(embed=self.embed(t(self.language, "gacha.trade_expired"), 0x95A5A6), view=None)
            except discord.HTTPException:
                pass
