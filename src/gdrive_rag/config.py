"""Settings: ``<data_dir>/config.json`` (mode 0600) overridden by ``GDRAG_*`` environment variables
and by the owner's secret files.

Folders follow MCP service layout v3 (``APP_NAME`` everywhere): config ``$XDG_CONFIG_HOME``, data
``$XDG_DATA_HOME``, state ``$XDG_STATE_HOME``, cache ``$XDG_CACHE_HOME``, file logs
``$XDG_STATE_HOME/log`` and runtime files ``$XDG_RUNTIME_DIR``, each with ``/mcp-gdrive-rag``.

Secrets the owner supplies (the embedding API key, the Google service-account key or OAuth client)
are files, never environment values: ``secret_path`` looks for ``GDRAG_<NAME>_FILE``, then
``$CREDENTIALS_DIRECTORY/<name>`` (systemd ``LoadCredential=``), then the secrets folder
(``GDRAG_SECRETS_DIR``, default ``$XDG_CONFIG_HOME/mcp-gdrive-rag/secrets``; ``/run/secrets`` in
Docker). Tokens the app obtains (``google/token.json``) and settings it writes stay in the data
folder. Nothing here prints a secret; ``public()`` reports only whether a key is set.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from . import netcheck

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "qwen/qwen3-embedding-8b"
DEFAULT_DIMENSIONS = 1024
DEFAULT_QUERY_INSTRUCTION = (
    "Given a search question, retrieve relevant passages from documents that answer it"
)
# never stored in config.json; local_root comes from GDRAG_LOCAL_ROOT only
DERIVED_FIELDS = {"data_dir", "embedding_key_from_secret", "google_secret_file", "local_root"}
LOCAL_ROOT_ENV = "GDRAG_LOCAL_ROOT"
AUTH_METHODS = ("none", "service_account", "oauth")

# Environment variable -> config field. Values from the environment win over config.json.
ENV_FIELDS = {
    "GDRAG_EMBEDDING_BASE_URL": "embedding_base_url",
    "GDRAG_EMBEDDING_MODEL": "embedding_model",
    "GDRAG_EMBEDDING_DIMENSIONS": "embedding_dimensions",
    "GDRAG_GOOGLE_AUTH": "google_auth",
    "GDRAG_SYNC_INTERVAL_MINUTES": "sync_interval_minutes",
    "GDRAG_OCR": "ocr_enabled",
    "GDRAG_OCR_LANGS": "ocr_langs",
}
DEFAULT_OCR_LANGS = "vie+eng"  # Tesseract language codes joined with "+"

# Owner-supplied secrets: file name -> the variable that may hold the file's path. An environment
# variable never holds a secret value (MCP service layout v3); these old names are ignored.
EMBEDDING_KEY_SECRET = "embedding-api-key"
GOOGLE_SECRET = "google-credentials"
SECRET_FILE_ENV = {
    EMBEDDING_KEY_SECRET: "GDRAG_EMBEDDING_API_KEY_FILE",
    GOOGLE_SECRET: "GDRAG_GOOGLE_CREDENTIALS_FILE",
}
RETIRED_SECRET_ENV = ("GDRAG_EMBEDDING_API_KEY", "GDRAG_GOOGLE_CREDENTIALS")
SECRETS_DIR_ENV = "GDRAG_SECRETS_DIR"
CACHE_DIR_ENV = "GDRAG_CACHE_DIR"
MAX_SECRET_BYTES = 1_000_000


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    embedding_base_url: str = DEFAULT_BASE_URL
    embedding_model: str = DEFAULT_MODEL
    embedding_api_key: str = ""
    embedding_key_origin: str = ""  # scheme://host:port the stored key was issued for
    embedding_dimensions: int = DEFAULT_DIMENSIONS
    query_instruction: str = DEFAULT_QUERY_INSTRUCTION
    google_auth: str = "none"
    sync_interval_minutes: int = 15
    ocr_enabled: bool = True
    ocr_langs: str = DEFAULT_OCR_LANGS
    chunk_chars: int = 1500
    chunk_overlap: int = 200
    embedding_key_from_secret: bool = False  # derived: the embedding-api-key secret file is set
    # derived: the google-credentials secret file (service-account key or OAuth client), if set
    google_secret_file: Path | None = None
    # derived: the folder local sources live in (GDRAG_LOCAL_ROOT, environment only, like
    # GDRAG_SECRETS_DIR); None = local sources are not available
    local_root: Path | None = None

    @property
    def db_path(self) -> Path:
        return self.data_dir / "index.sqlite3"

    @property
    def config_path(self) -> Path:
        return self.data_dir / "config.json"

    @property
    def google_dir(self) -> Path:
        return self.data_dir / "google"

    @property
    def service_account_file(self) -> Path:
        return self.google_dir / "service_account.json"

    @property
    def client_secret_file(self) -> Path:
        return self.google_dir / "client_secret.json"

    @property
    def token_file(self) -> Path:
        return self.google_dir / "token.json"

    @property
    def service_account_source(self) -> Path:
        """The service-account key Drive access reads: the secret file when the owner supplied
        one (read in place, never copied), else the key an admin tool imported into data."""
        return self.google_secret_file or self.service_account_file

    @property
    def client_secret_source(self) -> Path:
        """The OAuth client a sign-in reads: the secret file when set, else the imported one."""
        return self.google_secret_file or self.client_secret_file

    @property
    def work_dir(self) -> Path:
        """Scratch files of one sync (downloads, LibreOffice and xlsx copies): cache, deleted
        after each file, rebuilt by the next sync."""
        return cache_dir() / "work"

    @property
    def embedding_key_mismatch(self) -> bool:
        """A stored key is bound to the origin it was set for. When the address now points at
        another origin the key is not used (never sent), so a removed ``.env`` address cannot
        redirect it. A key from the ``embedding-api-key`` secret file is the owner's choice and is
        exempt."""
        if not self.embedding_api_key.strip() or self.embedding_key_from_secret:
            return False
        return self.embedding_key_origin != netcheck.origin(self.embedding_base_url)

    @property
    def embedding_warning(self) -> str | None:
        if not self.embedding_key_mismatch:
            return None
        return (
            "The stored embedding API key was set for "
            f"{self.embedding_key_origin} but the address is now "
            f"{netcheck.origin(self.embedding_base_url)}, so the key is not used and search is "
            "full-text only. Restore the address, or run set_embedding with a key for the new one."
        )

    @property
    def embeddings_enabled(self) -> bool:
        return bool(
            self.embedding_api_key.strip()
            and self.embedding_model.strip()
            and not self.embedding_key_mismatch
        )

    def public(self) -> dict[str, Any]:
        """Settings safe to print: the key is reported as set/unset only."""
        return {
            "data_dir": str(self.data_dir),
            "embedding_base_url": self.embedding_base_url,
            "embedding_model": self.embedding_model,
            "embedding_dimensions": self.embedding_dimensions,
            "embedding_api_key": "set" if self.embedding_api_key else "not set",
            "embedding_key_origin": (
                self.embedding_key_origin
                if self.embedding_api_key and not self.embedding_key_from_secret
                else ""
            ),
            "embedding_warning": self.embedding_warning,
            "google_auth": self.google_auth,
            "sync_interval_minutes": self.sync_interval_minutes,
            "ocr_enabled": self.ocr_enabled,
            "ocr_langs": self.ocr_langs,
        }


APP_NAME = "mcp-gdrive-rag"


def _xdg_dir(variable: str, *default: str) -> Path:
    """``$<variable>/mcp-gdrive-rag``; ``~/<default>`` when the variable is unset, empty or
    relative (the XDG base directory rule)."""
    xdg = os.environ.get(variable, "")
    base = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home().joinpath(*default)
    return (base / APP_NAME).resolve()


def default_data_dir() -> Path:
    """``$XDG_DATA_HOME/mcp-gdrive-rag``, default ``~/.local/share/mcp-gdrive-rag``."""
    return _xdg_dir("XDG_DATA_HOME", ".local", "share")


def config_dir() -> Path:
    """``$XDG_CONFIG_HOME/mcp-gdrive-rag``, default ``~/.config/mcp-gdrive-rag``: the direct
    install's ``service.env`` and ``secrets/``. The app never writes it."""
    return _xdg_dir("XDG_CONFIG_HOME", ".config")


def state_dir() -> Path:
    """``$XDG_STATE_HOME/mcp-gdrive-rag``, default ``~/.local/state/mcp-gdrive-rag``. The app keeps
    no state files (the sync lock and marker sit beside the data they guard), so it stays empty;
    named so no local root nests in it."""
    return _xdg_dir("XDG_STATE_HOME", ".local", "state")


def cache_dir() -> Path:
    """``GDRAG_CACHE_DIR``, else ``$XDG_CACHE_HOME/mcp-gdrive-rag`` (default
    ``~/.cache/mcp-gdrive-rag``); ``/cache`` in Docker. Only rebuildable scratch files; the app
    runs when it is empty or missing."""
    env = os.environ.get(CACHE_DIR_ENV, "").strip()
    if env:
        return Path(env).expanduser().resolve()
    return _xdg_dir("XDG_CACHE_HOME", ".cache")


def log_dir() -> Path:
    """``$XDG_STATE_HOME/log/mcp-gdrive-rag`` (systemd ``LogsDirectory=`` of a user unit). The app
    writes no file logs (journald or the Docker log driver keep stdout and stderr); named so no
    local root nests in it."""
    xdg = os.environ.get("XDG_STATE_HOME", "")
    base = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".local" / "state"
    return (base / "log" / APP_NAME).resolve()


def runtime_dir() -> Path | None:
    """``$XDG_RUNTIME_DIR/mcp-gdrive-rag`` when ``XDG_RUNTIME_DIR`` is set (systemd
    ``RuntimeDirectory=``); unused by the app, named so no local root nests in it."""
    xdg = os.environ.get("XDG_RUNTIME_DIR", "")
    return (Path(xdg) / APP_NAME).resolve() if xdg and Path(xdg).is_absolute() else None


def secrets_dir() -> Path:
    """``GDRAG_SECRETS_DIR``, else ``$XDG_CONFIG_HOME/mcp-gdrive-rag/secrets`` (mode 0700, one
    0600 file per secret); ``/run/secrets`` in Docker."""
    env = os.environ.get(SECRETS_DIR_ENV, "").strip()
    return Path(env).expanduser().resolve() if env else config_dir() / "secrets"


def credentials_dir() -> Path | None:
    """``$CREDENTIALS_DIRECTORY``: where systemd puts the files of ``LoadCredential=``."""
    value = os.environ.get("CREDENTIALS_DIRECTORY", "").strip()
    return Path(value).resolve() if value else None


def secret_path(name: str) -> Path | None:
    """The file that holds secret ``name``, or ``None`` when it is not set. Order:
    ``GDRAG_<NAME>_FILE`` alone when it is set, else ``$CREDENTIALS_DIRECTORY/<name>``, then the
    secrets folder (the fallback when ``LoadCredential=`` is not used). A
    missing or empty file means not set, so an install can keep an empty placeholder."""
    for candidate in _secret_candidates(name):
        try:
            if (
                candidate.is_file()
                and candidate.stat().st_size > 0
                and os.access(candidate, os.R_OK)
            ):
                return candidate
        except OSError:
            continue
    return None


def secret_unreadable(name: str) -> bool:
    """A non-empty file for secret ``name`` exists but this user cannot read it (owner or mode
    wrong, such as a Compose secret not owned by uid 10001)."""
    for candidate in _secret_candidates(name):
        try:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return not os.access(candidate, os.R_OK)
        except OSError:
            continue
    return False


def _secret_candidates(name: str) -> list[Path]:
    explicit = os.environ.get(SECRET_FILE_ENV.get(name, ""), "").strip()
    if explicit:  # the owner named the file: look nowhere else
        return [Path(explicit).expanduser()]
    credentials = credentials_dir()
    candidates = [] if credentials is None else [credentials / name]
    candidates.append(secrets_dir() / name)
    return candidates


def read_secret(name: str) -> str:
    """The text of secret ``name`` (stripped), ``""`` when it is not set or cannot be read."""
    path = secret_path(name)
    if path is None:
        return ""
    try:
        if path.stat().st_size > MAX_SECRET_BYTES:
            return ""
        return path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return ""


def secret_kind(path: Path) -> str | None:
    """``service_account`` or ``oauth_client`` for a Google credential file, else ``None``."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    if not isinstance(value, dict):
        return None
    if value.get("type") == "service_account":
        return "service_account"
    installed = value.get("installed")
    if isinstance(installed, dict) and installed.get("client_id"):
        return "oauth_client"
    return None


def runtime_dirs() -> list[Path]:
    """The direct install's runtime folder ``~/.mcp-gdrive-rag`` and, when the interpreter runs
    from a virtual environment, that environment (``sys.prefix``)."""
    folders = [(Path.home() / f".{APP_NAME}").resolve()]
    if sys.prefix != sys.base_prefix:
        folders.append(Path(sys.prefix).resolve())
    return folders


def resolve_data_dir(value: str | Path | None = None) -> Path:
    """``--data-dir``, then ``GDRAG_DATA_DIR``, else ``default_data_dir()``."""
    if value:
        return Path(value).expanduser().resolve()
    env = os.environ.get("GDRAG_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    return default_data_dir()


def load_settings(data_dir: str | Path | None = None, *, use_env: bool = True) -> Settings:
    root = resolve_data_dir(data_dir)
    settings = Settings(data_dir=root)
    stored = read_config(root)
    values: dict[str, Any] = {}
    for key in (
        *ENV_FIELDS.values(),
        "embedding_api_key",
        "embedding_key_origin",
        "query_instruction",
        "chunk_chars",
        "chunk_overlap",
    ):
        if key in stored:
            values[key] = stored[key]
    if use_env:
        local_root = os.environ.get(LOCAL_ROOT_ENV, "").strip()
        if local_root:
            values["local_root"] = Path(local_root).expanduser()
        for env_name, key in ENV_FIELDS.items():
            raw = os.environ.get(env_name)
            if raw is not None and raw.strip():
                values[key] = raw.strip()
        key_text = read_secret(EMBEDDING_KEY_SECRET)
        if key_text:
            values["embedding_api_key"] = key_text
            values["embedding_key_from_secret"] = True
        google = secret_path(GOOGLE_SECRET)
        if google is not None:
            values["google_secret_file"] = google
            # GDRAG_GOOGLE_AUTH still wins; a service-account file selects its method
            if (
                not os.environ.get("GDRAG_GOOGLE_AUTH", "").strip()
                and secret_kind(google) == "service_account"
            ):
                values["google_auth"] = "service_account"
    legacy = bool(
        str(stored.get("embedding_api_key") or "").strip()
        and not str(stored.get("embedding_key_origin") or "").strip()
    )
    if legacy:
        # A key stored before keys were bound to an origin: bind it to the address in effect now
        # (environment included), which is where it has been sent so far, and record that once
        # so a later change of the address cannot redirect it.
        address = str(values.get("embedding_base_url") or DEFAULT_BASE_URL).strip().rstrip("/")
        values["embedding_key_origin"] = netcheck.origin(address)
        if use_env:
            save_config(root, {"embedding_key_origin": values["embedding_key_origin"]})
    return _coerce(replace(settings, **values))


def _coerce(settings: Settings) -> Settings:
    ocr = settings.ocr_enabled
    if isinstance(ocr, str):
        ocr = ocr.strip().lower() not in {"0", "false", "no", "off"}
    auth = str(settings.google_auth).strip().lower().replace("-", "_")
    if auth not in AUTH_METHODS:
        raise ValueError(f"google_auth must be one of: {', '.join(AUTH_METHODS)}")
    dimensions = int(settings.embedding_dimensions)
    if not 32 <= dimensions <= 8192:
        raise ValueError("embedding_dimensions must be between 32 and 8192")
    return replace(
        settings,
        embedding_base_url=str(settings.embedding_base_url).strip().rstrip("/"),
        embedding_model=str(settings.embedding_model).strip(),
        embedding_api_key=str(settings.embedding_api_key).strip(),
        embedding_key_origin=str(settings.embedding_key_origin or "").strip(),
        embedding_dimensions=dimensions,
        google_auth=auth,
        sync_interval_minutes=max(1, int(settings.sync_interval_minutes)),
        ocr_enabled=bool(ocr),
        ocr_langs=_ocr_langs(settings.ocr_langs),
        chunk_chars=int(settings.chunk_chars),
        chunk_overlap=int(settings.chunk_overlap),
    )


def _ocr_langs(value: object) -> str:
    langs = [part.strip() for part in str(value or "").replace(",", "+").split("+")]
    langs = [part for part in langs if part]
    if not langs or not all(re.fullmatch(r"[A-Za-z0-9_]+", part) for part in langs):
        raise ValueError('ocr_langs must be Tesseract language codes such as "vie+eng"')
    return "+".join(langs)


def setting_origins(data_dir: Path) -> dict[str, str]:
    """Where each setting comes from, never its value: ``environment (GDRAG_...)``, ``stored``
    (config.json, written by the CLI or an admin tool) or ``default``. The environment wins."""
    stored = read_config(data_dir)
    origins: dict[str, str] = {}
    for env_name, key in ENV_FIELDS.items():
        if os.environ.get(env_name, "").strip():
            origins[key] = f"environment ({env_name})"
        elif key in stored:
            origins[key] = "stored"
        else:
            origins[key] = "default"
    if read_secret(EMBEDDING_KEY_SECRET):
        origins["embedding_api_key"] = f"secret file ({EMBEDDING_KEY_SECRET})"
    elif str(stored.get("embedding_api_key") or "").strip():
        origins["embedding_api_key"] = "stored"
    else:
        origins["embedding_api_key"] = "default"
    google = secret_path(GOOGLE_SECRET)
    if (
        google is not None
        and not os.environ.get("GDRAG_GOOGLE_AUTH", "").strip()
        and secret_kind(google) == "service_account"
    ):
        origins["google_auth"] = f"secret file ({GOOGLE_SECRET})"
    return origins


def environment_conflicts(changes: dict[str, Any]) -> list[str]:
    """Names of ``GDRAG_*`` variables that hold a different value for a field in ``changes``.
    Such a change would be overridden by the environment, so callers refuse it."""
    names: list[str] = []
    for env_name, key in ENV_FIELDS.items():
        raw = os.environ.get(env_name, "").strip()
        if key in changes and raw and raw.rstrip("/") != str(changes[key]).strip().rstrip("/"):
            names.append(env_name)
    if "embedding_api_key" in changes:
        held = read_secret(EMBEDDING_KEY_SECRET)
        if held and held != str(changes["embedding_api_key"]).strip():
            names.append(f"the {EMBEDDING_KEY_SECRET} secret file")
    return names


def set_from_outside() -> set[str]:
    """Config fields an environment variable or a secret file sets; stored values never win."""
    fields = {key for name, key in ENV_FIELDS.items() if os.environ.get(name, "").strip()}
    if read_secret(EMBEDDING_KEY_SECRET):
        fields.add("embedding_api_key")
    return fields


def read_config(data_dir: Path) -> dict[str, Any]:
    path = data_dir / "config.json"
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(f"config file is not valid JSON: {path}") from exc
    return value if isinstance(value, dict) else {}


def save_config(data_dir: Path, changes: dict[str, Any]) -> Settings:
    """Merge ``changes`` into config.json (written atomically with mode 0600)."""
    allowed = {f for f in asdict(Settings(data_dir=data_dir)) if f not in DERIVED_FIELDS}
    unknown = set(changes) - allowed
    if unknown:
        raise ValueError(f"unknown config keys: {', '.join(sorted(unknown))}")
    with config_lock(data_dir):  # the read-merge-write is one step, across threads and processes
        current = read_config(data_dir)
        current.update(changes)
        write_private(data_dir / "config.json", json.dumps(current, indent=2, ensure_ascii=False))
    return load_settings(data_dir, use_env=False)


@contextlib.contextmanager
def config_lock(data_dir: Path) -> Iterator[None]:
    """Exclusive lock for every read-merge-write of config.json. ``flock`` locks belong to the
    open file, so it also serialises threads of this process, not only other processes."""
    ensure_private_dir(data_dir)
    with (data_dir / ".config.lock").open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextlib.contextmanager
def token_lock(token_file: Path) -> Iterator[None]:
    """Exclusive lock shared by the OAuth token refresh-write and ``remove_google_auth``."""
    ensure_private_dir(token_file.parent)
    with (token_file.parent / ".token.lock").open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def ensure_private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        path.chmod(0o700)


def write_private(path: Path, payload: str | bytes) -> None:
    """Atomically write a secret-bearing file with mode 0600."""
    ensure_private_dir(path.parent)
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload.encode("utf-8") if isinstance(payload, str) else payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        path.chmod(0o600)
    finally:
        Path(temporary).unlink(missing_ok=True)
