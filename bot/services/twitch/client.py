from services.twitch.api import TwitchApiMixin
from services.twitch.auth import TwitchAuthMixin
from services.twitch.request import TwitchHttpMixin


class TwitchService(
    TwitchAuthMixin,
    TwitchHttpMixin,
    TwitchApiMixin,
):

    TOKEN_URL = "https://id.twitch.tv/oauth2/token"
    STREAMS_URL = "https://api.twitch.tv/helix/streams"
    USERS_URL = "https://api.twitch.tv/helix/users"

    def __init__(
        self,
        client_id: str,
        client_secret: str,
    ):
        self.client_id = client_id
        self.client_secret = client_secret

        self.access_token: str | None = None
