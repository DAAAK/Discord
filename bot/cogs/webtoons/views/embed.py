from datetime import datetime

import discord


class WebtoonEmbedMixin:

    # =====================================================
    # EMBED
    # =====================================================

    def create_embed(self) -> discord.Embed:

        status, entries = self.pages[self.page]

        status_name = self.STATUS_DISPLAY.get(status, status)

        content = "\n".join(
            f"**{name}** (Chap. {chapter})" for name, chapter in entries
        )

        counts = self.get_counts()

        total = len(self.webtoons)

        embed = discord.Embed(title="📚 Webtoons", color=discord.Color.blue())

        embed.add_field(name=status_name, value=content, inline=False)

        summary = (
            f"Page {self.page + 1}/{len(self.pages)}\n"
            f"• Total: **{total}** webtoons\n"
            f"• 🔴 To Read: **{counts['To Read']}**\n"
            f"• 🟠 On Going: **{counts['On Going']}**\n"
            f"• 🟡 Up to Date: **{counts['Up to Date']}**\n"
            f"• 🟢 Done: **{counts['Done']}**\n"
            f"• 🕒 "
            f"{datetime.now().strftime('%d/%m/%Y %H:%M')}"
        )

        embed.add_field(name="\u200b", value=summary, inline=False)

        return embed
