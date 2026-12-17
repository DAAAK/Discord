from cogs.twitch.commands.add_streamer import AddStreamerMixin
from cogs.twitch.commands.delete_streamer import DeleteStreamerMixin
from cogs.twitch.commands.streamers import StreamersMixin
from cogs.twitch.commands.update_streamer import UpdateStreamerMixin


class TwitchCommandsMixin(
    DeleteStreamerMixin,
    UpdateStreamerMixin,
    AddStreamerMixin,
    StreamersMixin,
):
    pass
