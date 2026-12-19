import config
from core import DiscordBot

bot = DiscordBot()

bot.run(config.DISCORD_TOKEN)