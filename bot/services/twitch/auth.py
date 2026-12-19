import aiohttp


class TwitchAuthMixin:

    # =====================================================
    # TOKEN
    # =====================================================

    async def get_access_token(
        self,
        force_refresh: bool = False,
    ) -> str:

        if self.access_token and not force_refresh:
            return self.access_token

        async with aiohttp.ClientSession() as session:

            async with session.post(
                self.TOKEN_URL,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "grant_type": "client_credentials",
                },
            ) as response:

                if response.status != 200:

                    text = await response.text()

                    raise RuntimeError(
                        "Impossible de récupérer le token Twitch : "
                        f"{response.status} - {text}"
                    )

                data = await response.json()

                self.access_token = data["access_token"]

                return self.access_token

    # =====================================================
    # HEADERS
    # =====================================================

    async def get_headers(
        self,
    ) -> dict[str, str]:

        token = await self.get_access_token()

        return {
            "Client-ID": self.client_id,
            "Authorization": f"Bearer {token}",
        }
