import importlib
import sys

import pytest


@pytest.fixture
def config(monkeypatch):
    for name in ("DISCORD_TOKEN", "DATABASE_URL", "TWITCH_CLIENT_ID", "TWITCH_CLIENT_SECRET"):
        monkeypatch.setenv(name, "x")
    sys.modules.pop("config", None)
    return importlib.import_module("config")


def test_windows_path_on_linux_falls_back_to_installed_ffmpeg(config, monkeypatch):
    monkeypatch.setenv("FFMPEG_PATH", r"E:\ffmpeg\bin\ffmpeg.exe")
    monkeypatch.setattr(config.shutil, "which", lambda name: "/usr/bin/ffmpeg" if name == "ffmpeg" else None)
    assert config.find_ffmpeg() == "/usr/bin/ffmpeg"


def test_valid_path_is_kept(config, monkeypatch, tmp_path):
    binary = tmp_path / "ffmpeg"
    binary.write_text("")
    monkeypatch.setenv("FFMPEG_PATH", str(binary))
    assert config.find_ffmpeg() == str(binary)


def test_missing_variable_uses_installed_ffmpeg(config, monkeypatch):
    monkeypatch.delenv("FFMPEG_PATH", raising=False)
    monkeypatch.setattr(config.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    assert config.find_ffmpeg() == "/usr/bin/ffmpeg"
