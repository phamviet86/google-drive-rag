"""Client API keys: the key file, the CLI, and the guard in front of ``/mcp`` on a real server."""

from __future__ import annotations

import contextlib
import io
import json
import logging
import stat
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from email.message import Message
from pathlib import Path

import pytest
import uvicorn
from helpers import FakeDrive, make_service
from test_mcp_http import call, free_port

from gdrive_rag import api_keys
from gdrive_rag.api_keys import (
    UNKNOWN_THRESHOLD,
    FailedAttemptLimiter,
    KeyStore,
    KeyVerifier,
    RedactSecrets,
    install_log_redaction,
    parse,
    redact,
)
from gdrive_rag.cli import main
from gdrive_rag.server import SyncLoop, create_app
from gdrive_rag.service import Service

ROOT = "folderAAAAAAAAAAAA"
INIT = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "t", "version": "1"},
        },
    }
).encode()


@pytest.fixture()
def service(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Service:
    monkeypatch.delenv("GDRAG_ALLOWED_HOSTS", raising=False)
    drive = FakeDrive()
    drive.add_root(ROOT, "Kế toán")
    drive.put(ROOT, "doc1111111111111", "hoa-don.txt", "Hóa đơn tiền điện".encode())
    built = make_service(tmp_path / "data", drive)
    built.add_sources([ROOT])
    built.sync()
    return built


@contextlib.contextmanager
def running(service: Service, verifier: KeyVerifier | None = None) -> Iterator[str]:
    port = free_port()
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(service, None, verifier), host="127.0.0.1", port=port, log_level="warning"
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    loop = SyncLoop(service, run_at_start=False)
    loop.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    assert server.started
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        loop.close()
        server.should_exit = True
        thread.join(timeout=10)


def post(
    url: str, headers: dict[str, str] | None = None, path: str = "/mcp", body: bytes = INIT
) -> tuple[int, Message, bytes]:
    request = urllib.request.Request(
        f"{url}{path}",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **(headers or {}),
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


def bearer(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


def cli(data: Path, *argv: str, capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = main(["--data-dir", str(data), "key", *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_key_file_holds_only_the_digest(tmp_path: Path) -> None:
    store = KeyStore(tmp_path)
    created = store.create("claude-code")
    assert created.full.startswith(f"gdr_{created.key_id}_")
    assert parse(created.full) == (created.key_id, created.full.split("_", 2)[2])
    path = tmp_path / "api_keys.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    text = path.read_text()
    secret = created.full.split("_", 2)[2]
    assert secret not in text and created.full not in text
    (row,) = json.loads(text)["keys"]
    assert row["sha256"] == api_keys.digest(secret)
    assert row["name"] == "claude-code" and row["revoked_at"] is None
    assert not (tmp_path / "config.json").exists()  # keys never go into config.json


def test_names_are_checked_and_unique_while_active(tmp_path: Path) -> None:
    store = KeyStore(tmp_path)
    store.create("codex")
    with pytest.raises(KeyError):
        store.create("codex")
    with pytest.raises(ValueError):
        store.create("Bad Name")
    assert store.revoke("codex") is not None
    store.create("codex")  # the name is free again after revoking
    assert [k["name"] for k in store.list(include_revoked=True)] == ["codex", "codex"]


def test_revoke_prefers_the_id_over_a_name(tmp_path: Path) -> None:
    """A key may be named like another key's id; the id wins, even once it is revoked."""
    store = KeyStore(tmp_path)
    by_name = store.create("placeholder")
    by_id = store.create("codex")
    rows = json.loads(store.path.read_text())
    rows["keys"][0]["name"] = by_id.key_id  # the older key, so it comes first in the file
    store.path.write_text(json.dumps(rows))
    revoked = store.revoke(by_id.key_id)
    assert revoked == {"key_id": f"gdr_{by_id.key_id}", "name": "codex"}
    assert store.revoke(by_id.key_id) is None  # repeating it does not reach the other key
    assert [row["key_id"] for row in store.list()] == [f"gdr_{by_name.key_id}"]
    assert store.revoke(f"gdr_{by_name.key_id}") is not None


def test_parse_rejects_malformed_values() -> None:
    for value in ("", "gdr", "gdr_x_y", "gwk_0123abcd_s", "gdr_0123abcd_", "gdr_0123ABCD_s"):
        assert parse(value) is None
    assert parse("gdr_0123abcd_a_b-c") == ("0123abcd", "a_b-c")


def test_cli_create_list_revoke(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = tmp_path / "data"
    code, out, err = cli(data, "create", "--name", "claude-code", capsys=capsys)
    assert code == 0
    key = out.strip()
    assert parse(key) is not None and "\n" not in key
    assert "only once" in err and key not in err
    key_id = f"gdr_{key.split('_')[1]}"
    code, out, err = cli(data, "list", capsys=capsys)
    assert code == 0 and key_id in out and "claude-code" in out
    assert key not in out and key.split("_", 2)[2] not in out
    code, out, _ = cli(data, "list", "--json", capsys=capsys)
    (item,) = json.loads(out)
    assert item["key_id"] == key_id and "sha256" not in item and key not in out
    assert cli(data, "create", "--name", "claude-code", capsys=capsys)[0] == 1
    code, out, _ = cli(data, "revoke", key_id, capsys=capsys)
    assert code == 0 and "revoked" in out and key not in out
    assert cli(data, "revoke", "claude-code", capsys=capsys)[0] == 3
    assert json.loads(cli(data, "list", "--json", capsys=capsys)[1]) == []
    listed = json.loads(cli(data, "list", "--all", "--json", capsys=capsys)[1])
    assert listed[0]["revoked_at"]
    cli(data, "create", "--name", "codex", capsys=capsys)
    assert cli(data, "revoke", "codex", capsys=capsys)[0] == 0  # by name


def test_no_key_configured_fails_closed(service: Service) -> None:
    with running(service) as url:
        status, headers, _ = post(url)
        assert status == 401
        assert headers["WWW-Authenticate"] == 'Bearer realm="mcp"'
        status, headers, _ = post(url, bearer("gdr_0123abcd_" + "x" * 43))
        assert status == 401
        assert headers["WWW-Authenticate"] == 'Bearer realm="mcp", error="invalid_token"'


def test_healthz_needs_no_key(service: Service) -> None:
    with running(service) as url, urllib.request.urlopen(f"{url}/healthz") as response:
        assert json.loads(response.read()) == {"ok": True}


def test_valid_key_works_and_bad_keys_get_one_generic_401(service: Service) -> None:
    store = KeyStore(service.settings.data_dir)
    key = store.create("claude-code").full
    key_id, secret = key.split("_", 2)[1:]
    with running(service) as url:
        status, _, body = post(url, bearer(key))
        assert status == 200 and b"serverInfo" in body
        answers = []
        for headers in (
            bearer(f"gdr_{key_id}_{secret[:-1]}x"),  # wrong secret
            bearer("not-a-key"),  # malformed
            bearer("gdr_ffffffff_" + secret),  # unknown id
            {"Authorization": f"Basic {key}"},  # another scheme
            {"Authorization": key},  # no scheme
        ):
            status, got, body = post(url, headers)
            assert status == 401
            assert got["WWW-Authenticate"] == 'Bearer realm="mcp", error="invalid_token"'
            answers.append(body)
        assert len(set(answers)) == 1  # the same words whatever was wrong
        store.revoke("claude-code")
        status, got, _ = post(url, bearer(key))
        assert status == 401 and 'error="invalid_token"' in got["WWW-Authenticate"]


def test_key_in_the_query_string_is_refused(service: Service) -> None:
    key = KeyStore(service.settings.data_dir).create("claude-code").full
    with running(service) as url:
        for name in ("key", "token", "api_key", "access_token", "API_KEY"):
            status, headers, body = post(url, bearer(key), path=f"/mcp?{name}={key}")
            assert status == 400, name
            assert json.loads(body)["error"] == "invalid_request"
            assert "WWW-Authenticate" not in headers


def test_key_created_by_the_cli_works_without_restart(
    service: Service, capsys: pytest.CaptureFixture[str]
) -> None:
    data = service.settings.data_dir
    with running(service) as url:
        assert post(url)[0] == 401
        code, out, _ = cli(data, "create", "--name", "codex", capsys=capsys)
        assert code == 0
        key = out.strip()
        tools = {tool.name for tool in call(url, "tools/list", key=key).tools}
        assert "search" in tools
        assert cli(data, "revoke", "codex", capsys=capsys)[0] == 0
        assert post(url, bearer(key))[0] == 401


def test_failed_attempts_are_limited(service: Service) -> None:
    now = [1000.0]
    store = KeyStore(service.settings.data_dir)
    key = store.create("claude-code").full
    key_id = key.split("_")[1]
    verifier = KeyVerifier(store, FailedAttemptLimiter(clock=lambda: now[0]))
    wrong = bearer(f"gdr_{key_id}_" + "w" * 43)
    with running(service, verifier) as url:
        assert [post(url, wrong)[0] for _ in range(5)] == [401] * 5
        retries = []
        for _ in range(4):
            status, headers, _ = post(url, wrong)
            assert status == 429
            retries.append(int(headers["Retry-After"]))
        assert retries == [1, 2, 4, 8]
        for _ in range(10):
            post(url, wrong)
        assert int(post(url, wrong)[1]["Retry-After"]) == 300  # doubling stops at 300 s
        now[0] += 61  # the window has passed
        assert post(url, wrong)[0] == 401
        assert post(url, bearer(key))[0] == 200  # success resets this key id
        assert [post(url, wrong)[0] for _ in range(5)] == [401] * 5
        unknown = [post(url, bearer("garbage"))[0] for _ in range(31)]
        assert unknown == [401] * 30 + [429]
        status, headers, _ = post(url)
        assert status == 429 and headers["Retry-After"] == "60"
        now[0] += 61
        assert post(url, bearer(key))[0] == 200


def test_failed_attempt_limiter_is_bounded() -> None:
    now = [1000.0]
    limiter = FailedAttemptLimiter(clock=lambda: now[0])
    answers = [limiter.fail_known("0123abcd") for _ in range(2000)]
    assert answers[:15] == [None] * 5 + [1, 2, 4, 8, 16, 32, 64, 128, 256, 300]
    assert set(answers[15:]) == {300}
    unknown = [limiter.fail_unknown() for _ in range(2000)]
    assert unknown == [None] * UNKNOWN_THRESHOLD + [60] * (2000 - UNKNOWN_THRESHOLD)
    assert len(limiter.per_key["0123abcd"]) < 20
    assert len(limiter.unknown) == UNKNOWN_THRESHOLD + 1
    now[0] += 59  # still inside the window of the newest failures
    assert limiter.fail_known("0123abcd") == 300 and limiter.fail_unknown() == 60
    now[0] += 1.5  # only the failure just above is left
    assert limiter.fail_known("0123abcd") is None and limiter.fail_unknown() is None


def test_unreadable_key_file_is_503(service: Service) -> None:
    (service.settings.data_dir / "api_keys.json").write_text("{not json")
    with running(service) as url:
        status, headers, _ = post(url, bearer("gdr_0123abcd_" + "x" * 43))
        assert status == 503 and headers["Retry-After"] == "5"


def test_foreign_host_is_refused_before_the_key(service: Service) -> None:
    key = KeyStore(service.settings.data_dir).create("claude-code").full
    with running(service) as url:
        assert post(url, {"Host": "evil.example.com"})[0] == 421
        assert post(url, {"Host": "evil.example.com", **bearer(key)})[0] == 421
        assert post(url, {"Origin": "https://evil.example.com", **bearer(key)})[0] == 403


def send(
    url: str, method: str, path: str, headers: dict[str, str] | None = None
) -> tuple[int, Message, bytes]:
    """One request with no body (``post`` sends an MCP ``initialize``)."""
    request = urllib.request.Request(f"{url}{path}", headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read()


NO_OAUTH = [
    ("GET", "/.well-known/oauth-protected-resource"),
    ("GET", "/.well-known/oauth-protected-resource/mcp"),
    ("GET", "/.well-known/oauth-authorization-server"),
    ("GET", "/.well-known/openid-configuration"),
    ("POST", "/register"),
    ("GET", "/register"),
]


def test_oauth_discovery_is_404_without_a_key_and_not_counted(service: Service) -> None:
    """Clients that try OAuth first (Claude Code, MCP Inspector) learn there is none and show the
    hint, instead of "Dynamic Client Registration rejected (HTTP 401)"."""
    now = [1000.0]
    store = KeyStore(service.settings.data_dir)
    key = store.create("claude-code").full
    verifier = KeyVerifier(store, FailedAttemptLimiter(clock=lambda: now[0]))
    with running(service, verifier) as url:
        for _ in range(8):  # more than both limits would allow if these were failures
            for method, path in NO_OAUTH:
                status, headers, body = send(url, method, path)
                assert status == 404, path
                assert "WWW-Authenticate" not in headers
                assert "Authorization: Bearer" in json.loads(body)["error_description"]
        assert send(url, "GET", NO_OAUTH[0][1], bearer(key))[0] == 404  # a key changes nothing
        assert send(url, "GET", NO_OAUTH[0][1], {"Host": "evil.example.com"})[0] == 421
        for path in ("/registerx", "/well-known/x", "/other"):  # other paths still need a key
            assert send(url, "GET", path)[0] == 401, path
        unknown = [post(url, bearer("garbage"))[0] for _ in range(31)]
        assert unknown == [401] * 27 + [429] * 4  # only the 3 above counted, not the 404s
        assert post(url, bearer(key))[0] == 200


def test_get_on_mcp_is_405_and_post_is_unaffected(service: Service) -> None:
    """The stateless server has no SSE stream for GET; before this GET hung open forever."""
    now = [1000.0]
    store = KeyStore(service.settings.data_dir)
    key = store.create("claude-code").full
    verifier = KeyVerifier(store, FailedAttemptLimiter(clock=lambda: now[0]))
    stream = {"Accept": "text/event-stream"}
    with running(service, verifier) as url:
        for headers in ({}, bearer(key), bearer("garbage")):
            for _ in range(12):
                status, got, body = send(url, "GET", "/mcp", {**stream, **headers})
                assert status == 405
                assert got["Allow"] == "POST"
                assert "WWW-Authenticate" not in got
                assert json.loads(body)["error"]["message"].startswith("Method Not Allowed")
        assert send(url, "GET", "/mcp", {**stream, "Host": "evil.example.com"})[0] == 421
        assert send(url, "DELETE", "/mcp")[0] == 401  # DELETE still goes through the key check
        status, got, body = send(url, "DELETE", "/mcp", bearer(key))
        assert status == 405 and b"Session termination not supported" in body
        status, _, body = post(url, bearer(key))
        assert status == 200 and b"serverInfo" in body
        assert post(url)[0] == 401
        garbage = [post(url, bearer("garbage"))[0] for _ in range(30)]
        assert garbage == [401] * 28 + [429] * 2  # the two 401s above counted, the 405s not
        assert call(url, "search", {"query": "hóa đơn"}, key=key).structured_content["results"]
        with urllib.request.urlopen(f"{url}/healthz") as response:
            assert json.loads(response.read()) == {"ok": True}


def test_port_less_proxy_host_and_https_origin(
    service: Service, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A tunnel that sends ``Host: mcp.example.com`` (no port) works once that exact name is in
    GDRAG_ALLOWED_HOSTS, and so does its ``https://`` origin."""
    monkeypatch.setenv("GDRAG_ALLOWED_HOSTS", " MCP.example.com , other.example:*")
    key = KeyStore(service.settings.data_dir).create("claude-code").full
    with running(service) as url:
        proxied = {"Host": "mcp.example.com", **bearer(key)}
        assert post(url, proxied)[0] == 200
        assert post(url, {**proxied, "Origin": "https://mcp.example.com"})[0] == 200
        assert post(url, {**proxied, "Origin": "https://evil.example.com"})[0] == 403
        assert post(url, {"Host": "mcp.example.com"})[0] == 401  # the key is still required
        assert post(url, {"Host": "mcp.example.com:8443", **bearer(key)})[0] == 421
        assert post(url, {"Host": "other.example:9000", **bearer(key)})[0] == 200
        assert post(url, {"Host": "other.example", **bearer(key)})[0] == 421


def test_keys_never_reach_the_logs(service: Service, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    caplog.handler.addFilter(RedactSecrets())
    store = KeyStore(service.settings.data_dir)
    key = store.create("claude-code").full
    with running(service) as url:
        post(url, bearer(key))
        post(url, bearer(key[:-1] + "x"))
        post(url, path=f"/mcp?key={key}")
        call(url, "search", {"query": "hóa đơn"}, key=key)
        logging.getLogger("gdrive_rag").warning("header was Bearer %s", key)
    text = caplog.text + "\n".join(r.getMessage() for r in caplog.records)
    assert key not in text and key.split("_", 2)[2] not in text
    assert "Bearer <redacted>" in text


def test_redaction() -> None:
    key = "gdr_0123abcd_" + "s_e-cret" * 5
    assert key not in redact(f"got {key} here")
    assert redact("Authorization: Bearer abc.def") == "Authorization: Bearer <redacted>"
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "key %s", (key,), None)
    RedactSecrets().filter(record)
    assert key not in record.getMessage()


def test_exceptions_are_redacted_in_the_log() -> None:
    key = "gdr_0123abcd_" + "s_e-cret" * 5
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(RedactSecrets())
    logger = logging.Logger("gdrive_rag_test_exceptions")
    logger.addHandler(handler)
    try:
        try:
            raise ValueError(f"bad header Bearer {key}")
        except ValueError as exc:
            raise RuntimeError(f"request with {key} failed") from exc
    except RuntimeError:
        logger.exception("unhandled error")
    text = stream.getvalue()
    assert key not in text
    assert "unhandled error\nTraceback" in text and "test_exceptions_are_redacted" in text
    assert "ValueError: bad header" in text and "gdr_<redacted> failed" in text


def test_install_log_redaction_is_idempotent() -> None:
    logger = logging.getLogger("gdrive_rag_test_redaction")
    handler = logging.StreamHandler()
    logger.addHandler(handler)
    try:
        install_log_redaction("gdrive_rag_test_redaction")
        install_log_redaction("gdrive_rag_test_redaction")
        assert sum(isinstance(f, RedactSecrets) for f in handler.filters) == 1
    finally:
        logger.removeHandler(handler)


def test_last_used_is_written_at_most_once_a_minute(tmp_path: Path) -> None:
    now = [1000.0]
    store = KeyStore(tmp_path)
    key = store.create("codex").full
    writes: list[str] = []
    real_touch = store.touch

    def touch(key_id: str) -> None:
        writes.append(key_id)
        real_touch(key_id)

    store.touch = touch  # type: ignore[method-assign]
    verifier = KeyVerifier(store, clock=lambda: now[0])
    for _ in range(3):
        assert isinstance(verifier.verify(f"Bearer {key}"), str)
    assert len(writes) == 1 and store.list()[0]["last_used_at"]
    now[0] += 61
    verifier.verify(f"Bearer {key}")
    assert len(writes) == 2


def test_admin_tools_switch_does_not_bypass_keys(
    service: Service, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GDRAG_ADMIN_TOOLS", "1")
    with running(service) as url:
        assert post(url)[0] == 401


def test_a_log_call_with_wrong_arguments_hides_them() -> None:
    record = logging.LogRecord("x", logging.ERROR, __file__, 1, "key %s %s", ("gdr_secret",), None)
    assert RedactSecrets().filter(record)
    assert "gdr_secret" not in record.getMessage()
    assert record.args is None
