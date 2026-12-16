import json
import os
import stat
import subprocess
from pathlib import Path

import pytest
from helpers import owner_secret

from gdrive_rag.cli import main
from gdrive_rag.config import load_settings, resolve_data_dir

FAKE_KEY = {
    "type": "service_account",
    "client_email": "reader@example-project.iam.gserviceaccount.com",
    "private_key": "-----BEGIN PRIVATE KEY-----\nnot-a-real-key\n-----END PRIVATE KEY-----\n",
}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "GDRAG_DATA_DIR",
        "GDRAG_HOST",
        "GDRAG_PORT",
        "GDRAG_EMBEDDING_API_KEY",
        "GDRAG_EMBEDDING_BASE_URL",
        "GDRAG_EMBEDDING_MODEL",
        "GDRAG_GOOGLE_AUTH",
        "GDRAG_GOOGLE_CREDENTIALS",
        "GDRAG_DRIVE_LINKS",
        "GDRAG_SECRETS_DIR",
    ):
        monkeypatch.delenv(name, raising=False)


def test_setup_from_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data"
    owner = tmp_path / "config" / "secrets"
    owner_secret(monkeypatch, owner, "embedding-api-key", "sk-test-secret-value")
    owner_secret(monkeypatch, owner, "google-credentials", json.dumps(FAKE_KEY))
    monkeypatch.setenv(
        "GDRAG_DRIVE_LINKS", "https://drive.google.com/drive/folders/folderAAAAAAAAAAAA"
    )
    assert main(["--data-dir", str(data), "--json", "setup", "--yes"]) == 0
    output = capsys.readouterr().out
    assert "sk-test-secret-value" not in output and "not-a-real-key" not in output
    report = json.loads(output)
    assert report["google"] == "service_account"  # read from the secret file in place
    assert report["sources"][0]["ok"] is True  # added; resolved on the first sync
    assert report["embeddings"] == "on"
    settings = load_settings(data, use_env=False)
    assert settings.embedding_api_key == ""  # a secret file is never copied into config.json
    assert not settings.service_account_file.exists() and not settings.google_dir.exists()
    assert load_settings(data).google_auth == "service_account"
    assert not settings.config_path.exists()  # nothing to store: every input came from outside
    assert stat.S_IMODE(data.stat().st_mode) == 0o700

    assert main(["--data-dir", str(data), "--json", "status"]) == 0
    status = capsys.readouterr().out
    assert "sk-test-secret-value" not in status
    assert json.loads(status)["sources"][0]["root_id"] == "folderAAAAAAAAAAAA"

    assert main(["--data-dir", str(data), "source", "list"]) == 0
    assert "folderAAAAAAAAAAAA" in capsys.readouterr().out
    # it comes from GDRAG_DRIVE_LINKS, so it would be added back at the next start: refused
    assert main(["--data-dir", str(data), "--json", "source", "remove", "1"]) == 2
    assert "GDRAG_DRIVE_LINKS" in capsys.readouterr().out
    monkeypatch.delenv("GDRAG_DRIVE_LINKS")
    assert main(["--data-dir", str(data), "--json", "source", "remove", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["documents_removed"] == 0


def test_bad_inputs_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = str(tmp_path / "d")
    assert main(["--data-dir", data, "--json", "source", "add", "https://example.com/x"]) == 2
    assert main(["--data-dir", data, "--json", "source", "remove", "nothing"]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text('{"type": "authorized_user"}')
    assert (
        main(["--data-dir", data, "--json", "auth", "google", "--service-account", str(bad)]) == 2
    )
    assert "not a service-account key" in capsys.readouterr().out


@pytest.fixture()
def served(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, int]]:
    """The addresses ``serve`` was asked to listen on; no server is started."""
    calls: list[tuple[str, int]] = []
    monkeypatch.setattr(
        "gdrive_rag.server.serve", lambda _data, host, port: calls.append((host, port))
    )
    return calls


@pytest.mark.parametrize("empty", ["", "  "])
def test_empty_host_and_port_mean_not_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, served: list[tuple[str, int]], empty: str
) -> None:
    monkeypatch.setenv("GDRAG_HOST", empty)
    monkeypatch.setenv("GDRAG_PORT", empty)
    data = str(tmp_path / "d")
    assert main(["--data-dir", data, "key", "list"]) == 0
    assert main(["--data-dir", data, "serve"]) == 0
    assert served == [("127.0.0.1", 8765)]


@pytest.mark.parametrize(("host", "expected"), [(None, "0.0.0.0"), ("", "0.0.0.0"), ("::", "::")])
def test_docker_command_keeps_its_default_host(
    tmp_path: Path, host: str | None, expected: str
) -> None:
    dockerfile = (Path(__file__).parent.parent / "Dockerfile").read_text(encoding="utf-8")
    command = json.loads(dockerfile.rsplit("\nCMD ", 1)[1])
    fake = tmp_path / "gdrive-rag"
    fake.write_text('#!/bin/sh\necho "$@"\n')
    fake.chmod(0o755)
    env = {"PATH": f"{tmp_path}{os.pathsep}{os.defpath}"}
    if host is not None:
        env["GDRAG_HOST"] = host
    result = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
    assert result.stdout.split() == ["serve", "--host", expected]


@pytest.mark.parametrize("bad", ["abc", "87.65", "-1", "70000"])
def test_invalid_port_stops_only_serve(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    served: list[tuple[str, int]],
    bad: str,
) -> None:
    monkeypatch.setenv("GDRAG_PORT", bad)
    data = str(tmp_path / "d")
    assert main(["--data-dir", data, "key", "list"]) == 0
    capsys.readouterr()
    assert main(["--data-dir", data, "serve"]) == 2
    out = capsys.readouterr().out
    assert "GDRAG_PORT must be a port number" in out
    assert bad not in out  # it may be a key pasted into the wrong line
    assert served == []
    assert main(["--data-dir", data, "serve", "--port", "9000"]) == 0  # the flag wins
    monkeypatch.setenv("GDRAG_HOST", "0.0.0.0")
    monkeypatch.setenv("GDRAG_PORT", "8800")
    assert main(["--data-dir", data, "serve"]) == 0
    assert served == [("127.0.0.1", 9000), ("0.0.0.0", 8800)]


def test_search_command_with_folder_and_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from helpers import FakeDrive, make_service

    import gdrive_rag.cli as cli

    drive = FakeDrive()
    drive.add_root("folderAAAAAAAAAAAA", "Gốc")
    drive.add_folder("folderSubSub00000", "Con", "folderAAAAAAAAAAAA")
    drive.put("folderAAAAAAAAAAAA", "fileTop000000000", "tren.txt", "hợp đồng gốc".encode())
    drive.put(
        "folderAAAAAAAAAAAA",
        "fileSub000000000",
        "duoi.txt",
        "hợp đồng con".encode(),
        parent="folderSubSub00000",
    )
    service = make_service(tmp_path, drive)
    service.add_sources(["folderAAAAAAAAAAAA"])
    service.sync()
    monkeypatch.setattr(cli, "_service", lambda args: service)

    def names(*extra: str) -> list[str]:
        assert main(["--json", "search", "hợp đồng", *extra]) == 0
        return sorted(r["file_name"] for r in json.loads(capsys.readouterr().out)["results"])

    assert names() == ["duoi.txt", "tren.txt"]
    assert names("--folder", "https://drive.google.com/drive/folders/folderSubSub00000") == [
        "duoi.txt"
    ]
    assert names("--file", "fileTop000000000", "--file", "fileSub000000000") == [
        "duoi.txt",
        "tren.txt",
    ]
    assert main(["--json", "search", "hợp đồng", "--folder", "folderMissing0000"]) == 2
    assert "folderMissing0000" in capsys.readouterr().out


def test_read_command_with_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from helpers import FakeDrive, make_service

    import gdrive_rag.cli as cli

    drive = FakeDrive()
    for root, name in (("folderAAAAAAAAAAAA", "Một"), ("folderBBBBBBBBBBBB", "Hai")):
        drive.add_root(root, name)
    drive.put("folderAAAAAAAAAAAA", "fileOnlyA0000000", "a.txt", "nội dung riêng".encode())
    service = make_service(tmp_path, drive)
    service.add_sources(["folderAAAAAAAAAAAA", "folderBBBBBBBBBBBB"])
    service.sync()
    monkeypatch.setattr(cli, "_service", lambda args: service)

    assert main(["--json", "read", "fileOnlyA0000000", "--source", "1"]) == 0
    assert json.loads(capsys.readouterr().out)["chunks"][0]["text"] == "nội dung riêng"
    assert main(["--json", "read", "fileOnlyA0000000"]) == 0
    capsys.readouterr()
    assert main(["--json", "read", "fileOnlyA0000000", "--source", "Hai"]) == 2
    output = json.loads(capsys.readouterr().out)
    assert output == {"ok": False, "error": "document fileOnlyA0000000 is not in source Hai"}
    assert main(["--json", "read", "fileOnlyA0000000", "--source", "9"]) == 2
    assert "unknown source" in capsys.readouterr().out


def test_default_data_dir_follows_xdg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    assert resolve_data_dir() == (home / ".local/share/mcp-gdrive-rag").resolve()
    monkeypatch.setenv("XDG_DATA_HOME", "")
    assert resolve_data_dir() == (home / ".local/share/mcp-gdrive-rag").resolve()
    monkeypatch.setenv("XDG_DATA_HOME", "relative/data")  # not absolute: ignored per XDG
    assert resolve_data_dir() == (home / ".local/share/mcp-gdrive-rag").resolve()
    xdg = tmp_path / "xdg-data"
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg))
    assert resolve_data_dir() == (xdg / "mcp-gdrive-rag").resolve()
    monkeypatch.setenv("GDRAG_DATA_DIR", str(tmp_path / "env"))
    assert resolve_data_dir() == (tmp_path / "env").resolve()
    assert resolve_data_dir(tmp_path / "flag") == (tmp_path / "flag").resolve()


def test_cli_uses_xdg_default_without_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    assert main(["key", "create", "--name", "t"]) == 0
    capsys.readouterr()
    assert (home / ".local/share/mcp-gdrive-rag/api_keys.json").is_file()
    assert not (home / ".gdrive-rag").exists()
