class TwitchApiMixin:

    # =====================================================
    # STREAM
    # =====================================================

    async def get_stream(
        self,
        username: str,
    ) -> dict | None:

        data = await self._get(
            self.STREAMS_URL,
            params={"user_login": username.lower()},
        )

        streams = data.get("data", [])

        if not streams:
            return None

        return streams[0]

    # =====================================================
    # USER
    # =====================================================

    async def get_user(
        self,
        username: str,
    ) -> dict | None:

        data = await self._get(
            self.USERS_URL,
            params={"login": username.lower()},
        )

        users = data.get("data", [])

        if not users:
            return None

        return users[0]

    # =====================================================
    # EXISTS
    # =====================================================

    async def user_exists(
        self,
        username: str,
    ) -> bool:

        user = await self.get_user(username)

        return user is not None
