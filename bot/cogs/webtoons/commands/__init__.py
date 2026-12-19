from cogs.webtoons.commands.add_webtoon import AddWebtoonMixin
from cogs.webtoons.commands.delete_webtoon import DeleteWebtoonMixin
from cogs.webtoons.commands.refresh import RefreshWebtoonsMixin
from cogs.webtoons.commands.update_webtoon import UpdateWebtoonMixin


class WebtoonCommandsMixin(
    DeleteWebtoonMixin,
    UpdateWebtoonMixin,
    AddWebtoonMixin,
    RefreshWebtoonsMixin,
):
    pass
