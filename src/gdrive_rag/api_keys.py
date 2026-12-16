"""Client API keys for ``/mcp``: storage, verification, failed-attempt limit and log redaction.

The behaviour follows mcp-agent-gateway's client keys (written anew here, not copied):

- A key is ``gdr_<8 hex id>_<token_urlsafe(32)>``; ``split("_", 2)`` parses it, because the
  urlsafe alphabet contains ``_``. Only the SHA-256 of the secret part is stored.
- Keys live in ``<data_dir>/api_keys.json`` (mode 0600, ``config.write_private``), changed only
  under an ``flock`` on ``<data_dir>/.api_keys.lock``. The server re-reads the file when its
  ``stat`` changes, so keys created or revoked by the CLI apply without a restart.
- Verification: ``Authorization: Bearer`` only, lookup by id, ``hmac.compare_digest`` (against a
  dummy digest for an unknown id, so every path costs one comparison), one generic answer for
  every failure. Failures are counted in memory per key id (5 per 60 s, then 429 with a
  Retry-After doubling up to 300 s) and for unknown or malformed values (more than 30 per 60 s,
  then 429 for 60 s); a success resets its key id.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import hashlib
import hmac
import json
import logging
import re
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import ensure_private_dir, write_private

log = logging.getLogger("gdrive_rag")

PREFIX = "gdr"
FILE_NAME = "api_keys.json"
LOCK_NAME = ".api_keys.lock"
ID_PATTERN = re.compile(r"^[0-9a-f]{8}$")
NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
DUMMY_DIGEST = hashlib.sha256(b"gdrive-rag-dummy-secret-for-constant-time-paths").hexdigest()
TOUCH_INTERVAL_S = 60.0
WINDOW_S = 60.0
PER_KEY_THRESHOLD = 5
UNKNOWN_THRESHOLD = 30
UNKNOWN_RETRY_S = 60
MAX_RETRY_S = 300
# Failures kept per window: just enough to reach the largest answer, so a flood of failures costs
# no more memory or arithmetic than that.
PER_KEY_KEPT = PER_KEY_THRESHOLD + MAX_RETRY_S.bit_length() + 1
UNKNOWN_KEPT = UNKNOWN_THRESHOLD + 1
REALM = 'Bearer realm="mcp"'


def digest(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat()


@dataclass(frozen=True)
class NewKey:
    full: str  # shown once; never stored
    key_id: str
    name: str


def parse(value: str) -> tuple[str, str] | None:
    """``(key_id, secret)`` of a ``gdr_<id>_<secret>`` value; None when malformed."""
    parts = value.split("_", 2)
    if len(parts) != 3:
        return None
    prefix, key_id, secret = parts
    if prefix != PREFIX or not ID_PATTERN.match(key_id) or not secret:
        return None
    return key_id, secret


class KeyStore:
    """``<data_dir>/api_keys.json``: ``{"keys": [{id, name, sha256, created_at, revoked_at,
    last_used_at}]}``. Reads are cached until the file's stat changes."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.path = self.data_dir / FILE_NAME
        self._guard = threading.Lock()
        self._stamp: tuple[int, int, int] | None = None
        self._rows: dict[str, dict[str, Any]] = {}

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        ensure_private_dir(self.data_dir)
        with (self.data_dir / LOCK_NAME).open("a+") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _read(self) -> list[dict[str, Any]]:
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        value = json.loads(text)
        keys = value.get("keys") if isinstance(value, dict) else None
        if not isinstance(keys, list) or not all(isinstance(k, dict) for k in keys):
            raise ValueError(f"{FILE_NAME} is not a valid key file")
        return keys

    def _write(self, keys: list[dict[str, Any]]) -> None:
        write_private(self.path, json.dumps({"keys": keys}, indent=2, ensure_ascii=False) + "\n")

    def _current(self) -> dict[str, dict[str, Any]]:
        """Rows by id, re-read only when the file changed (also picks up CLI changes)."""
        with self._guard:
            try:
                info = self.path.stat()
                stamp: tuple[int, int, int] | None = (info.st_mtime_ns, info.st_size, info.st_ino)
            except FileNotFoundError:
                stamp = None
            if stamp != self._stamp or stamp is None:
                self._rows = {str(row.get("id")): row for row in self._read()}
                self._stamp = stamp
            return self._rows

    def lookup(self, key_id: str) -> dict[str, Any] | None:
        return self._current().get(key_id)

    def active_count(self) -> int:
        return sum(1 for row in self._current().values() if not row.get("revoked_at"))

    def create(self, name: str) -> NewKey:
        if not NAME_PATTERN.match(name):
            raise ValueError(f"--name must match {NAME_PATTERN.pattern}")
        with self._locked():
            keys = self._read()
            if any(k.get("name") == name and not k.get("revoked_at") for k in keys):
                raise KeyError(f"an active key is already named {name}")
            taken = {k.get("id") for k in keys}
            key_id = secrets.token_hex(4)
            while key_id in taken:
                key_id = secrets.token_hex(4)
            secret = secrets.token_urlsafe(32)
            keys.append(
                {
                    "id": key_id,
                    "name": name,
                    "sha256": digest(secret),
                    "created_at": _now(),
                    "last_used_at": None,
                    "revoked_at": None,
                }
            )
            self._write(keys)
        return NewKey(f"{PREFIX}_{key_id}_{secret}", key_id, name)

    def list(self, include_revoked: bool = False) -> list[dict[str, Any]]:
        """Keys without their digest, oldest first."""
        return [
            {
                "key_id": f"{PREFIX}_{k.get('id')}",
                "name": k.get("name"),
                "created_at": k.get("created_at"),
                "last_used_at": k.get("last_used_at"),
                "revoked_at": k.get("revoked_at"),
            }
            for k in self._read()
            if include_revoked or not k.get("revoked_at")
        ]

    def revoke(self, ref: str) -> dict[str, Any] | None:
        """Revoke the active key whose id (with or without ``gdr_``) or name is ``ref``. A name may
        look like an id: the id of any key, active or revoked, wins over a name."""
        wanted = ref.strip()
        bare = wanted[len(PREFIX) + 1 :] if wanted.startswith(f"{PREFIX}_") else wanted
        with self._locked():
            keys = self._read()
            matches = [row for row in keys if row.get("id") == bare] or [
                row for row in keys if row.get("name") == wanted
            ]
            for row in matches:
                if not row.get("revoked_at"):
                    row["revoked_at"] = _now()
                    self._write(keys)
                    return {"key_id": f"{PREFIX}_{row['id']}", "name": row.get("name")}
        return None

    def touch(self, key_id: str) -> None:
        with self._locked():
            keys = self._read()
            for row in keys:
                if row.get("id") == key_id and not row.get("revoked_at"):
                    row["last_used_at"] = _now()
                    self._write(keys)
                    return


class FailedAttemptLimiter:
    """In-memory failure windows, keyed by key id, never by peer address."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.per_key: dict[str, deque[float]] = {}
        self.unknown: deque[float] = deque(maxlen=UNKNOWN_KEPT)
        self._guard = threading.Lock()

    def _trim(self, window: deque[float], now: float) -> None:
        while window and now - window[0] >= WINDOW_S:
            window.popleft()

    def fail_known(self, key_id: str) -> int | None:
        """Record a failure of an existing key id; Retry-After seconds once over the limit."""
        with self._guard:
            now = self.clock()
            window = self.per_key.setdefault(key_id, deque(maxlen=PER_KEY_KEPT))
            self._trim(window, now)
            window.append(now)
            over = len(window) - PER_KEY_THRESHOLD
        return None if over <= 0 else min(MAX_RETRY_S, 2 ** (over - 1))

    def fail_unknown(self) -> int | None:
        """Record a failure with no header, a malformed value or an unknown id."""
        with self._guard:
            now = self.clock()
            self._trim(self.unknown, now)
            self.unknown.append(now)
            count = len(self.unknown)
        return UNKNOWN_RETRY_S if count > UNKNOWN_THRESHOLD else None

    def success(self, key_id: str) -> None:
        with self._guard:
            self.per_key.pop(key_id, None)


@dataclass(frozen=True)
class AuthFailure:
    status: int  # 401 or 429
    error: str  # "" when no credentials were sent, else "invalid_token"
    retry_after_s: int | None = None

    @property
    def www_authenticate(self) -> str:
        return f'{REALM}, error="{self.error}"' if self.error else REALM


class KeyVerifier:
    """Checks an ``Authorization`` header against the key store; returns the key id or a
    failure. Raises only when the store itself cannot be read (the guard answers 503)."""

    def __init__(
        self,
        store: KeyStore,
        limiter: FailedAttemptLimiter | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.store = store
        self.limiter = limiter or FailedAttemptLimiter()
        self.clock = clock
        self._touched: dict[str, float] = {}

    def _unknown(self, error: str = "invalid_token") -> AuthFailure:
        retry = self.limiter.fail_unknown()
        return AuthFailure(429, error, retry) if retry is not None else AuthFailure(401, error)

    def _known(self, key_id: str) -> AuthFailure:
        retry = self.limiter.fail_known(key_id)
        if retry is not None:
            return AuthFailure(429, "invalid_token", retry)
        return AuthFailure(401, "invalid_token")

    def verify(self, authorization: str | None) -> str | AuthFailure:
        if not authorization:
            return self._unknown("")
        scheme, _, value = authorization.strip().partition(" ")
        if scheme.lower() != "bearer":
            hmac.compare_digest(DUMMY_DIGEST, digest(value))
            return self._unknown()
        parsed = parse(value.strip())
        if parsed is None:
            hmac.compare_digest(DUMMY_DIGEST, digest(value))
            return self._unknown()
        key_id, secret = parsed
        row = self.store.lookup(key_id)
        offered = digest(secret)
        if row is None:
            hmac.compare_digest(DUMMY_DIGEST, offered)
            return self._unknown()
        matches = hmac.compare_digest(str(row.get("sha256", "")), offered)
        if not matches or row.get("revoked_at"):
            return self._known(key_id)
        self.limiter.success(key_id)
        now = self.clock()
        last = self._touched.get(key_id)
        if last is None or now - last >= TOUCH_INTERVAL_S:
            self._touched[key_id] = now
            try:
                self.store.touch(key_id)
            except Exception:  # a busy or read-only disk must not turn a valid key into a 503
                log.warning("last_used_at not written for key %s_%s", PREFIX, key_id)
        return key_id


SECRET_PATTERNS = (
    (re.compile(r"gdr_[0-9a-f]{8}_[A-Za-z0-9_-]+"), "gdr_<redacted>"),
    (re.compile(r"(?i)(bearer\s+)\S+"), r"\1<redacted>"),
)


def redact(text: str) -> str:
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


class RedactSecrets(logging.Filter):
    """Rewrites a record's message and traceback so no client key or bearer value reaches a
    log."""

    formatter = logging.Formatter()

    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatter.formatException(record.exc_info)
        if record.exc_text:  # handlers print this text instead of formatting exc_info again
            record.exc_text = redact(record.exc_text)
        if record.stack_info:
            record.stack_info = redact(record.stack_info)
        try:
            message = record.getMessage()
        except Exception:
            # logging would print the raw arguments in its own error report
            record.msg = "log message dropped: its arguments do not fit its format"
            record.args = None
            return True
        cleaned = redact(message)
        if cleaned != message:
            record.msg, record.args = cleaned, None
        return True


def install_log_redaction(*logger_names: str) -> None:
    """Add ``RedactSecrets`` to every handler of the root logger and the named loggers."""
    for name in ("", *logger_names):
        for handler in logging.getLogger(name).handlers:
            if not any(isinstance(f, RedactSecrets) for f in handler.filters):
                handler.addFilter(RedactSecrets())


def no_keys_hint() -> str:
    return (
        "no client API key yet: /mcp answers 401 until you create one with "
        "`gdrive-rag key create --name <client>` (Docker: "
        "`docker compose exec gdrive-rag gdrive-rag key create --name <client>`)"
    )
