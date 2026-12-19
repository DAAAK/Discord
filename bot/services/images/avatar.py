from io import BytesIO

import aiohttp
from PIL import Image

import discord


async def download_avatar(user: discord.User | discord.Member) -> Image.Image:

    avatar_url = user.display_avatar.replace(size=256, format="png").url

    async with aiohttp.ClientSession() as session:
        async with session.get(avatar_url) as response:

            response.raise_for_status()

            data = await response.read()

    image = Image.open(BytesIO(data)).convert("RGBA")

    return image
