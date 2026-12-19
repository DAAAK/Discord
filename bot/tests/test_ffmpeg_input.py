import shlex

from cogs.music import ffmpeg_input

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux) Firefox/140", "Accept-Language": "en-us,en;q=0.5"}


def test_headers_survive_ffmpeg_argument_splitting(monkeypatch):
    # discord.py découpe before_options avec shlex.split : user-agent et en-têtes doivent rester entiers
    monkeypatch.setattr(ffmpeg_input, "supports_request_size", lambda: True)
    args = shlex.split(ffmpeg_input.ffmpeg_input_options(HEADERS))

    assert args[:2] == ["-request_size", str(ffmpeg_input.REQUEST_SIZE)]
    assert args[args.index("-user_agent") + 1] == HEADERS["User-Agent"]
    assert args[args.index("-headers") + 1] == "Accept-Language: en-us,en;q=0.5\r\n"


def test_old_ffmpeg_gets_no_request_size(monkeypatch):
    monkeypatch.setattr(ffmpeg_input, "supports_request_size", lambda: False)

    assert "-request_size" not in ffmpeg_input.ffmpeg_input_options(HEADERS)
    assert ffmpeg_input.ffmpeg_input_options({}) == ""
