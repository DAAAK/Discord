import aiohttp


class TwitchHttpMixin:

    # =====================================================
    # REQUEST
    # =====================================================

    async def _get(
        self,
        url: str,
        params: dict | None = None,
    ) -> dict:

        headers = await self.get_headers()

        async with aiohttp.ClientSession() as session:

            async with session.get(
                url,
                headers=headers,
                params=params,
            ) as response:

                # Token expiré / invalide
                if response.status == 401:

                    await self.get_access_token(force_refresh=True)

                    headers = await self.get_headers()

                    async with session.get(
                        url,
                        headers=headers,
                        params=params,
                    ) as retry_response:

                        if retry_response.status != 200:

                            text = await retry_response.text()

                            raise RuntimeError(
                                "Erreur Twitch API : "
                                f"{retry_response.status} "
                                f"- {text}"
                            )

                        return await retry_response.json()

                if response.status != 200:

                    text = await response.text()

                    raise RuntimeError(
                        "Erreur Twitch API : " f"{response.status} - {text}"
                    )

                return await response.json()
