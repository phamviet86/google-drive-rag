"""MCP service layout v3: secret files instead of secret environment values, the cache folder,
the log and runtime-file folders, and the no-nesting check over all of them."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
from helpers import FakeDrive, make_service, owner_secret

from gdrive_rag.admin import Admin
from gdrive_rag.config import (
    cache_dir,
    load_settings,
    log_dir,
    read_secret,
    runtime_dir,
    secret_path,
    secrets_dir,
    setting_origins,
)
from gdrive_rag.drive import DriveSourceError
from gdrive_rag.local import ROOT_NESTED, default_local_backend
from gdrive_rag.server import apply_environment
from gdrive_rag.service import Service

REPO = Path(__file__).resolve().parent.parent
FAKE_KEY = "sk-fake-test-key-not-real-0000000000"
SERVICE_ACCOUNT = json.dumps(
    {
        "type": "service_account",
        "client_email": "reader@project.iam.gserviceaccount.com",
        "private_key": "-----BEGIN PRIVATE KEY-----\nFAKE\n-----END PRIVATE KEY-----\n",
    }
)
OAUTH_CLIENT = json.dumps({"installed": {"client_id": "id.apps.googleusercontent.com"}})


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in (
        "GDRAG_SECRETS_DIR",
        "GDRAG_EMBEDDING_API_KEY",
        "GDRAG_GOOGLE_CREDENTIALS",
        "GDRAG_GOOGLE_AUTH",
        "GDRAG_DRIVE_LINKS",
        "GDRAG_DATA_DIR",
        "GDRAG_LOCAL_ROOT",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
        "XDG_STATE_HOME",
        "XDG_CACHE_HOME",
        "XDG_RUNTIME_DIR",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


def put(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_secret_lookup_order_and_empty_placeholders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    default = home / ".config" / "mcp-gdrive-rag" / "secrets"
    assert secrets_dir() == default.resolve()
    assert secret_path("embedding-api-key") is None
    put(default / "embedding-api-key", "")  # an empty placeholder means not set
    assert secret_path("embedding-api-key") is None and read_secret("embedding-api-key") == ""
    put(default / "embedding-api-key", "from-the-secrets-folder\n")
    assert read_secret("embedding-api-key") == "from-the-secrets-folder"
    folder = tmp_path / "secrets-env"
    monkeypatch.setenv("GDRAG_SECRETS_DIR", str(folder))
    assert secret_path("embedding-api-key") is None  # GDRAG_SECRETS_DIR replaces the default
    put(folder / "embedding-api-key", "from-gdrag-secrets-dir")
    assert read_secret("embedding-api-key") == "from-gdrag-secrets-dir"
    credentials = tmp_path / "run" / "credentials" / "mcp-gdrive-rag.service"
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(credentials))
    assert read_secret("embedding-api-key") == "from-gdrag-secrets-dir"  # LoadCredential failed
    put(credentials / "embedding-api-key", "from-load-credential")
    assert read_secret("embedding-api-key") == "from-load-credential"
    named = put(tmp_path / "elsewhere" / "key.txt", "from-the-file-variable")
    monkeypatch.setenv("GDRAG_EMBEDDING_API_KEY_FILE", str(named))
    assert read_secret("embedding-api-key") == "from-the-file-variable"
    named.unlink()  # a named file that is gone is not replaced by another place
    assert secret_path("embedding-api-key") is None


def test_secret_values_in_the_environment_are_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("GDRAG_EMBEDDING_API_KEY", FAKE_KEY)
    monkeypatch.setenv("GDRAG_GOOGLE_CREDENTIALS", str(tmp_path / "sa.json"))
    settings = load_settings(tmp_path / "data")
    assert settings.embedding_api_key == "" and not settings.embeddings_enabled
    assert settings.google_auth == "none"
    service = Service(lambda: load_settings(tmp_path / "data"))
    with caplog.at_level(logging.INFO, logger="gdrive_rag"):
        apply_environment(service)
    assert "GDRAG_EMBEDDING_API_KEY is no longer read" in caplog.text
    assert "GDRAG_GOOGLE_CREDENTIALS is no longer read" in caplog.text
    assert FAKE_KEY not in caplog.text
    assert "secret files: embedding-api-key not set, google-credentials not set" in caplog.text


def test_embedding_key_file_wins_and_is_never_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner_secret(monkeypatch, tmp_path / "owner", "embedding-api-key", FAKE_KEY + "\n")
    data = tmp_path / "data"
    settings = load_settings(data)
    assert settings.embedding_api_key == FAKE_KEY and settings.embedding_key_from_secret
    assert settings.embeddings_enabled and settings.embedding_warning is None
    assert setting_origins(data)["embedding_api_key"] == "secret file (embedding-api-key)"
    assert settings.public()["embedding_api_key"] == "set"
    assert FAKE_KEY not in json.dumps(settings.public())
    assert not (data / "config.json").exists() or FAKE_KEY not in (data / "config.json").read_text()


def test_empty_embedding_key_file_falls_back_to_the_stored_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What the comment on this secret in compose.yaml says."""
    owner_secret(monkeypatch, tmp_path / "owner", "embedding-api-key", "")
    data = tmp_path / "data"
    assert not load_settings(data).embeddings_enabled
    put(data / "config.json", json.dumps({"embedding_api_key": FAKE_KEY}))
    settings = load_settings(data)
    assert settings.embeddings_enabled and not settings.embedding_key_from_secret


def test_service_account_file_is_read_in_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret = owner_secret(monkeypatch, tmp_path / "owner", "google-credentials", SERVICE_ACCOUNT)
    data = tmp_path / "data"
    service = Service(lambda: load_settings(data))
    with caplog.at_level(logging.INFO, logger="gdrive_rag"):
        apply_environment(service)
    assert "google-credentials set" in caplog.text and "PRIVATE KEY" not in caplog.text
    settings = service.settings
    assert settings.google_auth == "service_account"
    assert settings.service_account_source == secret
    assert not settings.google_dir.exists()  # nothing copied into the data folder
    status = Admin(service).google_status()
    assert status["service_account_email"] == "reader@project.iam.gserviceaccount.com"
    assert status["credentials_secret_file"] is True
    assert status["method_from"] == "secret file (google-credentials)"
    assert status["locked_by_environment"] == ["google-credentials secret file"]
    monkeypatch.setenv("GDRAG_GOOGLE_AUTH", "oauth")  # that variable still wins
    assert load_settings(data).google_auth == "oauth"


def test_oauth_client_file_is_used_for_sign_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    secret = owner_secret(monkeypatch, tmp_path / "owner", "google-credentials", OAUTH_CLIENT)
    settings = load_settings(tmp_path / "data")
    assert settings.google_auth == "none"  # a client still needs the owner's sign-in
    assert settings.client_secret_source == secret
    put(secret, '{"type": "something-else"}')
    with caplog.at_level(logging.INFO, logger="gdrive_rag"):
        apply_environment(Service(lambda: load_settings(tmp_path / "data")))
    assert "neither a service-account key nor an OAuth Desktop client" in caplog.text


def test_oauth_sign_in_with_the_secret_file_stores_only_the_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from gdrive_rag.auth import oauth_sign_in

    owner_secret(monkeypatch, tmp_path / "owner", "google-credentials", OAUTH_CLIENT)
    settings = load_settings(tmp_path / "data")

    class Flow:
        def __init__(self, client: dict[str, object]) -> None:
            assert client == json.loads(OAUTH_CLIENT)

        def authorization_url(self) -> tuple[str, str]:
            return "https://accounts.google.com/o/oauth2/auth?state=S1", "S1"

        def fetch_token(self, code: str) -> str:
            assert code == "CODE1"
            return json.dumps({"refresh_token": "fake-refresh"})

    result = oauth_sign_in(
        settings, lambda _: "http://localhost:53682/?state=S1&code=CODE1", lambda _: None, Flow
    )
    assert result["method"] == "oauth"
    assert json.loads(settings.token_file.read_text())["refresh_token"] == "fake-refresh"
    assert not settings.client_secret_file.exists()  # the secret file is not copied
    assert load_settings(tmp_path / "data").google_auth == "oauth"


def test_folders_follow_xdg_and_overrides(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    monkeypatch.delenv("GDRAG_CACHE_DIR")
    assert cache_dir() == (home / ".cache" / "mcp-gdrive-rag").resolve()
    assert log_dir() == (home / ".local" / "state" / "log" / "mcp-gdrive-rag").resolve()
    assert runtime_dir() is None
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg-state"))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    assert cache_dir() == (tmp_path / "xdg-cache" / "mcp-gdrive-rag").resolve()
    assert log_dir() == (tmp_path / "xdg-state" / "log" / "mcp-gdrive-rag").resolve()
    assert runtime_dir() == (tmp_path / "run" / "mcp-gdrive-rag").resolve()
    monkeypatch.setenv("GDRAG_CACHE_DIR", "/cache")
    assert cache_dir() == Path("/cache")
    assert load_settings(tmp_path / "data").work_dir == Path("/cache") / "work"


def test_sync_runs_with_the_cache_folder_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / "cache"
    monkeypatch.setenv("GDRAG_CACHE_DIR", str(cache))
    drive = FakeDrive()
    drive.add_root("folderRoot0000000", "Kho")
    drive.put("folderRoot0000000", "fileDoc000000001", "ghi-chu.txt", "Biên bản họp kho".encode())
    service = make_service(tmp_path / "data", drive)
    service.add_sources(["https://drive.google.com/drive/folders/folderRoot0000000"])
    shutil.rmtree(cache, ignore_errors=True)
    report = service.sync()
    assert report["indexed"] == 1
    assert (cache / "work").is_dir() and not list((cache / "work").iterdir())
    assert not (tmp_path / "data" / "tmp").exists()  # no scratch files in the data folder
    shutil.rmtree(cache)  # losing the cache loses nothing
    assert service.search("biên bản")["results"]


def test_root_nested_in_cache_log_or_runtime_folders_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GDRAG_CACHE_DIR")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path / "run"))
    home = tmp_path / "home"
    data = put(tmp_path / "data" / "x", "x").parent
    credentials = tmp_path / "creds"
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", str(credentials))
    own = [
        home / ".cache" / "mcp-gdrive-rag" / "work",
        home / ".local" / "state" / "log" / "mcp-gdrive-rag",
        tmp_path / "run" / "mcp-gdrive-rag",
        credentials,
    ]
    for folder in own:
        put(folder / "f.txt", "inside an own folder")
        backend = default_local_backend(SimpleNamespace(local_root=folder, data_dir=data))
        with pytest.raises(DriveSourceError) as caught:
            backend.check()
        assert str(caught.value) == ROOT_NESTED
    docs = put(tmp_path / "docs" / "a.txt", "plain").parent
    default_local_backend(SimpleNamespace(local_root=docs, data_dir=data)).check()


def test_cli_signs_in_with_the_oauth_client_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """``auth google`` with no file uses the owner's OAuth client in place; importing another
    client or a service account stays refused while the secret file is set."""
    from gdrive_rag import auth
    from gdrive_rag.cli import main

    secret = owner_secret(monkeypatch, tmp_path / "owner", "google-credentials", OAUTH_CLIENT)
    used: list[dict[str, object]] = []

    def fake_sign_in(settings, ask, say, flow_factory=None):  # type: ignore[no-untyped-def]
        used.append(json.loads(settings.client_secret_source.read_text()))
        return {"method": "oauth"}

    monkeypatch.setattr(auth, "oauth_sign_in", fake_sign_in)
    data = ["--data-dir", str(tmp_path / "data"), "--json"]
    assert main([*data, "auth", "google"]) == 0
    assert used == [json.loads(secret.read_text())]
    other = put(tmp_path / "other.json", OAUTH_CLIENT)
    assert main([*data, "auth", "google", "--oauth-client", str(other)]) == 2
    assert "google-credentials secret file" in capsys.readouterr().out


def test_unreadable_secret_file_is_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    import os

    from gdrive_rag.config import secret_unreadable

    secret = owner_secret(monkeypatch, tmp_path / "owner", "embedding-api-key", FAKE_KEY)
    monkeypatch.setattr(os, "access", lambda path, mode: Path(path) != secret)
    assert secret_path("embedding-api-key") is None and secret_unreadable("embedding-api-key")
    with caplog.at_level(logging.INFO, logger="gdrive_rag"):
        apply_environment(Service(lambda: load_settings(tmp_path / "data")))
    assert "embedding-api-key secret file cannot be read by this user" in caplog.text
    assert FAKE_KEY not in caplog.text


def test_owner_documents_and_build_output_are_ignored() -> None:
    """``./local`` is the default document folder of compose.yaml, and the repository is public."""
    git = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert {"/local/", "build/", "*.egg-info/"} <= set(git)
    docker = (REPO / ".dockerignore").read_text(encoding="utf-8").splitlines()
    assert {"local", "build", "**/*.egg-info"} <= set(docker)


def test_user_unit_names_no_system_only_target() -> None:
    """The systemd user manager has no network-online.target, so waiting for it does nothing."""
    unit = (REPO / "deploy" / "mcp-gdrive-rag.service").read_text(encoding="utf-8")
    directives = [line for line in unit.splitlines() if not line.startswith("#")]
    assert "network-online.target" not in "\n".join(directives)
