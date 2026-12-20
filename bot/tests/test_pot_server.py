import services.pot_server as pot_server


def test_no_server_outside_docker(monkeypatch, tmp_path):
    # En local : ni dossier /opt/bgutil ni Deno, le bot démarre sans serveur
    monkeypatch.setattr(pot_server, "SERVER_HOME", str(tmp_path))
    monkeypatch.setattr(pot_server.shutil, "which", lambda _name: "/usr/local/bin/deno")
    assert pot_server.start_pot_server() is None

    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.ts").write_text("")
    monkeypatch.setattr(pot_server.shutil, "which", lambda _name: None)
    assert pot_server.start_pot_server() is None


def test_server_starts_like_the_official_image_but_on_localhost(monkeypatch, tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.ts").write_text("")
    started = {}

    class FakeProcess:
        def __init__(self, command, cwd, env, stdout):
            started.update(command=command, cwd=cwd, env=env)

        def poll(self):
            return 1  # arrêté : le suivi s'arrête tout de suite

    monkeypatch.setattr(pot_server, "SERVER_HOME", str(tmp_path))
    monkeypatch.setattr(pot_server.shutil, "which", lambda _name: "/usr/local/bin/deno")
    monkeypatch.setattr(pot_server.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(pot_server.threading, "Thread", lambda **_kwargs: type("T", (), {"start": lambda self: None})())

    assert pot_server.start_pot_server() is not None
    command = started["command"]
    assert command[:2] == ["/usr/local/bin/deno", "run"] and command[-1] == str(tmp_path / "src" / "main.ts")
    assert f"--allow-read={tmp_path / 'node_modules'}" in command
    assert "--host" not in command  # localhost seulement (défaut du serveur), rien d'exposé
    assert started["cwd"] == str(tmp_path) and started["env"]["DENO_DIR"] == str(tmp_path / ".cache" / "deno")
