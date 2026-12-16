# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow [Semantic Versioning](https://semver.org/). The install guide for the owner is `README.md` (Vietnamese).

## [Unreleased]

Tóm tắt: tài liệu được sửa cho khớp với hai lần cài thật bản 0.8.0 (Docker và chạy thẳng bằng systemd), cùng vài lỗi nhỏ trong mã. Lệnh ở bước 4 của cách Docker giờ chạy lại được sau khi thư mục `secrets` đã khóa, nên đổi khóa OpenRouter dùng đúng lệnh đó. README thêm lệnh sao lưu và khôi phục cho Docker (khôi phục đưa lại cả khóa agent đã thu hồi sau lúc sao lưu), cách gỡ cách chạy thứ hai, thứ tự đăng nhập Gmail trước khi dán link Drive, cách tắt tìm theo ý nghĩa và xóa quyền Google khi khóa nằm trong tệp, và nói rõ hai cách cài viết cho Linux, không hứa hỗ trợ macOS. Về mã: `GDRAG_HOST` hoặc `GDRAG_PORT` để trống nghĩa là không đặt và một cổng sai chỉ làm dừng `serve`; `key revoke` ưu tiên mã khóa hơn tên; nhật ký che khóa cả trong chi tiết lỗi; tệp dịch vụ systemd không còn chờ `network-online.target`. Không đọc lại tệp và không tính lại dữ liệu ý nghĩa.

### Fixed

- `serve`: `--host` and `--port` no longer take their defaults from `GDRAG_HOST` and `GDRAG_PORT` while the parser is built, where an empty `GDRAG_PORT=` raised a `ValueError` that stopped every command. Now the flag wins, then the variable, then `127.0.0.1:8765`; an empty value means not set, and an invalid port stops only `serve` (exit 2, and the message does not repeat the value).
- Docker: an empty `GDRAG_HOST=` in `.env` replaces the image's `GDRAG_HOST=0.0.0.0`, and since empty now means `127.0.0.1`, the published port would reach nothing. The image therefore starts `gdrive-rag serve --host "${GDRAG_HOST:-0.0.0.0}"`.
- `key revoke <ref>`: a key id (of any key, active or revoked) wins over a name, so a key named like another key's id is no longer revoked by that id; a name is tried only when no key has the id.
- Log redaction: `RedactSecrets` also rewrites the formatted traceback and stack info, not only the message, so a client key inside an exception text no longer reaches the log.
- The failed-attempt limiter keeps only as many failures per window as the largest answer needs, so a flood of failed requests no longer grows memory or the delay arithmetic.
- `deploy/mcp-gdrive-rag.service`: removed `Wants=` and `After=network-online.target`, which never ordered anything in a user manager. The comments now say that status `243/CREDENTIALS` also means a missing or unreadable secret file, and that the state folder must exist before the first start: systemd 254 and later otherwise make `~/.local/state/mcp-gdrive-rag` a symlink to the config folder.
- `.gitignore` and `.dockerignore` list the default `./local` documents folder, so it is neither committed nor sent to the image build; `.dockerignore` also skips `build`, `dist` and `*.egg-info`.

### Changed

- Docs: README step 4 of the Docker install is one command that can be repeated under `sudo` (once the folder was private, `secrets/*` no longer expanded and a second run failed). Key rotation, the 0.7.1 upgrade note and the troubleshooting lines use it, and it creates `./local` so Compose does not create it as root. `compose.yaml` says an empty `embedding-api-key` file falls back to a key stored by a command or tool, if any.
- Docs: Gmail sign-in (`auth google`) comes before the Drive links in both installs; `setup` saves a link Google has not confirmed, unlike `source add` and `add_source`. `embedding remove` and `auth remove` are refused while `embedding-api-key` or `google-credentials` hold a value, so README says to empty the file and restart. `source rules` without options only shows the current rules (`applied: False`); with an option it saves at once. Plain output is `applied: True` and `-`; `--json` gives `true` and `null`.
- Docs: new README sections for Docker backup and restore (tested commands; a restore brings back keys revoked since the backup) and for removing the direct install. The update steps delete `build/` and `src/*.egg-info` before `pip install`, copy the source with `rsync` or `git pull` so deleted files do not linger, and name `docker compose build --pull --no-cache` for new base-image and apt layers. The direct install creates the state folder first, explains `243/CREDENTIALS`, separates `stop` from `disable --now` (and how to start again), and adds `local:` sources after step 10. `GDRAG_HOST` and `GDRAG_PORT` have no effect in the systemd unit. In Docker, leave them unset: empty values, `0.0.0.0` and `8765` keep the container listening on `0.0.0.0:8765`, and any other value breaks the published port or the health check; the docs show a `compose.override.yaml` to change the published host port. `GDRAG_MEMORY_LIMIT=8g` limits nothing on a host with 8 GB of RAM or less.
- Docs: both installs are written for Linux. With 0.8.0 the Docker install was seen working on macOS with Docker Desktop and the direct install ran there without LibreOffice, Tesseract or autostart; no macOS support is promised.
- Docs: `SECURITY.md` names the Codex key file `~/.codex/mcp-gdrive-rag.env`, no longer claims the container sees only four folders (it also sees its image files, has a writable root file system and sets no `cap_drop` or `no-new-privileges`), and says what log redaction covers. Smaller fixes in `docs/` and `CLAUDE.md`: the extra OCR language edit of the `Dockerfile` line, `.env` changes need `up -d` while secret files need `restart`, `settings_from` can read `secret file (<name>)`, a `local_folder` error is normal without `GDRAG_LOCAL_ROOT`, `403` and `503` from the `curl` check, and the admin tools in Docker see only the two default secret files.

## [0.8.0] - 2026-12-16

Tóm tắt: các khóa bí mật giờ là tệp, không còn là giá trị trong `.env` hay `service.env`. Khóa tìm theo ý nghĩa nằm trong tệp `secrets/embedding-api-key`, tệp JSON quyền Google trong `secrets/google-credentials`; bản Docker đọc chúng ở `/run/secrets`, cách chạy thứ hai đọc từ `~/.config/mcp-gdrive-rag/secrets` qua systemd. Tệp trống nghĩa là chưa đặt, nhưng cả hai tệp phải có. Tệp tài khoản dịch vụ được đọc tại chỗ, không chép vào thư mục dữ liệu. Tệp tạm khi đọc tài liệu chuyển sang thư mục bộ nhớ đệm (`~/.cache/mcp-gdrive-rag`, trong Docker là `/cache`), xóa đi không mất gì. Nhật ký bản Docker dùng trình ghi `local` của Docker, tự xoay vòng. Không có mã chuyển đổi: `GDRAG_EMBEDDING_API_KEY` và `GDRAG_GOOGLE_CREDENTIALS` không còn được đọc, dịch vụ chỉ cảnh báo khi thấy chúng. Bản cài đang chạy phải chuyển khóa tìm theo ý nghĩa ra khỏi `.env` (hoặc `service.env`) vào tệp `secrets/embedding-api-key` trước khi cập nhật, nếu không tìm kiếm chỉ còn theo từ khóa (xem README, phần "Cập nhật lên bản mới"). Chỉ mục, khóa của agent và đăng nhập Google giữ nguyên; không đọc lại tệp và không tính lại dữ liệu ý nghĩa.

### Changed

- Folder layout follows MCP service layout v3. There is no migration code; existing installs follow the steps under Upgrade below.
- Secrets are files, never environment values. The owner's embedding API key is the file `embedding-api-key` and the Google service-account key or OAuth "Desktop app" client is the file `google-credentials`. The app looks for each in this order: the path in `GDRAG_EMBEDDING_API_KEY_FILE` or `GDRAG_GOOGLE_CREDENTIALS_FILE` (alone when set), `$CREDENTIALS_DIRECTORY/<name>` (systemd `LoadCredential=`), then the secrets folder (`GDRAG_SECRETS_DIR`, default `$XDG_CONFIG_HOME/mcp-gdrive-rag/secrets`). A missing or empty file means not set. `GDRAG_EMBEDDING_API_KEY` and `GDRAG_GOOGLE_CREDENTIALS` are no longer read; `serve` logs a warning naming each one that is still set, and logs which secret files are set (never a value or a path).
- A key from the `embedding-api-key` file wins over a stored key and is not bound to an address, as the environment key was; `set_embedding`, `remove_embedding` and `embedding set/remove` refuse to change it and name the file. `settings_from.embedding_api_key` reads `secret file (embedding-api-key)`.
- The `google-credentials` file is read in place: a service-account key selects `google_auth = service_account` and is used by Drive access without a copy in `<data_dir>/google/`; an OAuth client is used by `gdrive-rag auth google` (no file argument) to sign in, and the token Google returns stays in `<data_dir>/google/token.json`. While the file is set, `setup`, `auth google` with a file, `auth remove` and the Google admin tools refuse to change Google access and name the file. `google_auth_status` adds `credentials_secret_file`.
- `config import-env` imports only plain settings and `GDRAG_DRIVE_LINKS`; secret files stay files.
- Scratch files of a sync (downloads, LibreOffice and xlsx copies) moved from `<data_dir>/tmp` to the cache folder: `GDRAG_CACHE_DIR`, default `$XDG_CACHE_HOME/mcp-gdrive-rag`; `/cache` in Docker, in the container layer. The app runs when the cache folder is empty or missing.
- No nesting: the local root is also refused when it equals, holds or lies inside the cache folder, the file-log folder (`$XDG_STATE_HOME/log/mcp-gdrive-rag`), the runtime-file folder (`$XDG_RUNTIME_DIR/mcp-gdrive-rag`), the default secrets folder or `$CREDENTIALS_DIRECTORY`.
- Docker: `compose.yaml` grants the two files as Compose secrets (`file: ./secrets/<name>`, read at `/run/secrets/<name>`) instead of bind-mounting `./secrets` at `/secrets`; the image sets `GDRAG_SECRETS_DIR=/run/secrets` and `GDRAG_CACHE_DIR=/cache`. The service logs through the `local` driver instead of capped `json-file`.
- `deploy/mcp-gdrive-rag.service`: `LoadCredential=` for both files, `ConfigurationDirectory=`, `StateDirectory=`, `CacheDirectory=`, `LogsDirectory=` and `RuntimeDirectory=` with mode 0700, `GDRAG_CACHE_DIR=%C/mcp-gdrive-rag`, and `%E` paths for the config folder. If the host's systemd refuses `LoadCredential=` in a user unit, deleting those two lines leaves the app reading the secrets folder.
- `.env.example` holds no secret value; README, `docs/` and `SECURITY.md` describe the secret files and the folders of every category.

### Upgrade

- From 0.7.1 or earlier: before `docker compose up -d --build` (or the direct-mode update), move the embedding key out of `.env` / `service.env` into `secrets/embedding-api-key` (Docker: `./secrets` beside `compose.yaml`, owner 10001, mode 600; direct mode: `~/.config/mcp-gdrive-rag/secrets`) and delete the `GDRAG_EMBEDDING_API_KEY` line. A `GDRAG_GOOGLE_CREDENTIALS` file becomes `secrets/google-credentials` and the line goes too. Create whichever of the two files is missing, empty if unused: Compose refuses to start without both. Direct mode: copy the new `deploy/mcp-gdrive-rag.service` to `~/.mcp-gdrive-rag/` and `systemctl --user daemon-reload`. Forgetting the key leaves search FTS-only with a warning in the log. A key typed through `setup` or `set_embedding` and stored in `config.json` keeps working. The data volume and `~/.local/share/mcp-gdrive-rag` are kept: the index, client keys and `token.json` survive, nothing is re-read or re-embedded.
- Version 0.7.1's behaviour is kept: 404 for OAuth discovery paths and 405 for methods other than POST and DELETE on `/mcp`.

## [0.7.1] - 2026-12-16

Tóm tắt: khi agent được thêm mà quên header `Authorization`, Claude Code và MCP Inspector giờ báo rõ dịch vụ không dùng OAuth và cần gửi `Authorization: Bearer <khóa>`, thay vì lỗi khó hiểu `Dynamic Client Registration rejected (HTTP 401)`. Lệnh `GET` vào `/mcp` giờ được trả lời ngay bằng `405` thay vì giữ kết nối mở mãi. Không đổi cách tìm, cách đồng bộ hay các công cụ MCP; không đọc lại tệp và không tính lại dữ liệu ý nghĩa.

### Fixed

- OAuth discovery and registration (`/.well-known/…`, such as `oauth-protected-resource`, `oauth-authorization-server` and `openid-configuration`, and `/register` with any method) now answer 404 with no key, no `WWW-Authenticate` and no failed-attempt count, after the Host/Origin checks. The body says the server has no OAuth and to send `Authorization: Bearer <key>`. Clients set up without the header (Claude Code, MCP Inspector) used to report `Dynamic Client Registration rejected (HTTP 401): {"error":"unauthorized",...}`; they now report `Dynamic Client Registration rejected (HTTP 404): {"error":"not_found","error_description":"this server has no OAuth: send the header Authorization: Bearer <key> (gdrive-rag key create)"}`. Other unknown paths still get 401 without a key.
- `GET /mcp` (and any other method but POST and DELETE) now answers 405 with `Allow: POST`, before the key check, instead of opening a `text/event-stream` that the stateless server never wrote to and never closed. MCP Inspector and `mcp-remote` try that stream after `initialize` and carry on over POST; the official Python SDK client and Claude Code do not open it. DELETE is unchanged (the SDK's 405 "Session termination not supported", after the key check).

## [0.7.0] - 2026-12-16

Tóm tắt: README được viết lại theo khung chuẩn, vẫn giữ đủ hướng dẫn cài đặt và sử dụng; phần tra cứu chuyển sang `docs/` (cấu hình, công cụ MCP, xử lý sự cố) và có thêm `SECURITY.md`. Các thư mục cài đặt theo chuẩn chung cho dịch vụ MCP: bản Docker dùng tệp `compose.yaml` và ổ dữ liệu `mcp-gdrive-rag-data`; cách chạy thứ hai dùng `~/.mcp-gdrive-rag` (chương trình), `~/.config/mcp-gdrive-rag` (thiết lập và `secrets`) và `~/.local/share/mcp-gdrive-rag` (dữ liệu, thứ cần sao lưu). Thư mục gốc cho nguồn trên VPS (`GDRAG_LOCAL_ROOT`) giờ bị từ chối nếu nó là `/`, thư mục nhà, hoặc chứa hay nằm trong các thư mục riêng của dịch vụ; khi đó nguồn `local:` dừng, báo lỗi trong `sync_status` và không xóa gì. Nhật ký bản Docker giữ tối đa 3 tệp 10 MB; README nói cách xem nhật ký ở cả hai cách chạy và cách chuyển giữa Docker và cách chạy thứ hai. Đây là cài mới: không có hướng dẫn chuyển từ bản cài cũ. Không đọc lại tệp và không tính lại dữ liệu ý nghĩa.

### Added

- No nesting for local sources (MCP service layout v2): the local root (`GDRAG_LOCAL_ROOT`) is refused when its real path (symlinks followed) is `/`, the home folder, or equals, contains or lies inside one of the service's own folders: runtime (`~/.mcp-gdrive-rag` and the running virtual environment), config (`$XDG_CONFIG_HOME/mcp-gdrive-rag`), data, state (`$XDG_STATE_HOME/mcp-gdrive-rag`) and `GDRAG_SECRETS_DIR`. The refusal is a source error on every call, so local sources stop, Google sources go on and nothing is deleted; `sync_status.local_folder.error` says why without naming a path, and `serve` logs it at startup. `add_source` also refuses a `local:` path that is `/` or the home folder. The existing protection stays: the data and secrets folders are never listed or read when they reach the root another way (a second mount of the same folder, matched by device and inode). Docker (`/local`, `/data`, `/secrets`) is unaffected.

### Changed

- Docs: README rewritten to the house README framework (purpose line, CI badge, capabilities, requirements, install, quick start, usage, configuration, security, troubleshooting, documentation map, contributing, license). It keeps the complete install and usage steps: Docker and the direct systemd run ("Cách chạy thứ hai"), Google access, client keys, "Kết nối với agent" for Claude Code, Codex, Antigravity and other clients, sources, path rules and upgrades. Reference material moved to `docs/configuration.md` (every `GDRAG_*` variable with its default), `docs/tools.md` (every MCP tool, including the seven admin tools) and `docs/troubleshooting.md` (symptom, cause, fix, including HTTP 400, 401, 403, 421, 429 and 503). New `SECURITY.md`: supported versions, how to report, network exposure, client keys, source and admin tools, where secrets live. The README no longer says an OAuth client given through `GDRAG_GOOGLE_CREDENTIALS` can be signed in with `setup`: while that variable is set, `setup` and `auth google` refuse to change Google access.
- Folder layout follows MCP service layout v2 (v1 plus the rules below). Installs are fresh; there is no migration code and no upgrade path from an earlier install.
- Default data dir is `$XDG_DATA_HOME/mcp-gdrive-rag` (`~/.local/share/mcp-gdrive-rag` when `XDG_DATA_HOME` is unset or not absolute) instead of `~/.gdrive-rag`. `--data-dir` and `GDRAG_DATA_DIR` still take precedence; Docker still uses `/data`.
- Docker: `docker-compose.yml` renamed to `compose.yaml`. The data volume is now `mcp-gdrive-rag-data` (explicit name); the pinned legacy name `google-drive-rag_gdrive-rag-data` is gone, so an index in the old volume is not used.
- `deploy/mcp-gdrive-rag.service`: runs `~/.mcp-gdrive-rag/.venv/bin/gdrive-rag` with working directory `~/.mcp-gdrive-rag`, `GDRAG_DATA_DIR=%h/.local/share/mcp-gdrive-rag`, `GDRAG_SECRETS_DIR=%h/.config/mcp-gdrive-rag/secrets` and `EnvironmentFile=-%h/.config/mcp-gdrive-rag/service.env`; installed with `systemctl --user link` from its copy in `~/.mcp-gdrive-rag`. Logs stay in journald.
- README direct install: creates the runtime, config (0700), secrets (0700) and data folders, installs the venv in `~/.mcp-gdrive-rag`, keeps the Google JSON in `~/.config/mcp-gdrive-rag/secrets`, and adds a `gdrive-rag` shell function that runs the CLI with `service.env` and the secrets folder. Backup notes name the Docker volume and `~/.local/share/mcp-gdrive-rag`. The Codex key file moved from `~/.config/mcp-gdrive-rag/codex.env` to `~/.codex/mcp-gdrive-rag.env` (client keys stay with the client). The section "Cập nhật từ bản cài cũ tên google-drive-rag" is removed.
- `compose.yaml`: the service sets `logging: {driver: json-file, options: {max-size: "10m", max-file: "3"}}`, because Docker's default keeps container logs without limit. The direct install logs only to journald; the service writes no log files. README and `docs/configuration.md` say how to read logs in both modes.
- Docs: README says how to switch between Docker and the direct install (stop one, install the other fresh, point it at the same local folder; `local:` IDs stay the same, the index does not move, so the first sync reads everything again), that the service promises no isolation (the direct install reads what its user can read), and that `GDRAG_LOCAL_HOST_DIR` must not be `/`, the home folder or a folder holding the clone. `docs/tools.md` notes every tool answers within seconds (syncs run in the background), so a proxy's ~100 s request limit does not cut one. The `mcp-remote` route was tested end to end (initialize, tools/list, tools/call), so the README no longer calls it untested. `SECURITY.md` lists 0.7.x as supported.

## [0.6.0] - 2026-12-16

Tóm tắt: agent phải có khóa truy cập (tạo bằng `gdrive-rag key create --name <tên>`, chỉ hiện một lần) mới gọi được dịch vụ; chưa tạo khóa nào thì mọi lần gọi `/mcp` đều bị từ chối, còn `/healthz` vẫn mở. README hướng dẫn đưa khóa cho Claude Code, Codex và Antigravity, và thêm cách chạy thẳng trên VPS không cần Docker (dịch vụ systemd). Dự án cũng đổi tên từ google-drive-rag thành mcp-gdrive-rag: bản cài cũ cần dừng container cũ bằng `sudo docker compose -p google-drive-rag down` (không thêm `-v`) rồi `sudo docker compose up -d --build` (xem README, phần "Cập nhật từ bản cài cũ tên google-drive-rag"). Chỉ mục được giữ nguyên, không đọc lại tệp và không tính lại dữ liệu ý nghĩa. GitHub cũng tự tạo release khi một số phiên bản mới vào `main` và CI đạt.

### Added

- Client API keys for `/mcp`, with the behaviour of mcp-agent-gateway's client keys (written anew in `api_keys.py`). Keys are `gdr_<8 hex id>_<secret>`; only the SHA-256 of the secret is stored, in `<data_dir>/api_keys.json` (mode 0600, written under a file lock; no database migration). New CLI commands: `gdrive-rag key create --name <name>` prints the key once on stdout, `key list [--all] [--json]` never shows secrets, `key revoke <id|name>`. A running server sees created and revoked keys without a restart. No MCP tool manages keys.
- `KeyGuard` ASGI middleware in front of the MCP app: `/healthz` stays open; Host and Origin are checked first (421 / 403, as before); a key in the query string (`key`, `token`, `api_key`, `access_token`) is refused with 400; then `Authorization: Bearer <key>` is required, with one generic 401 and `WWW-Authenticate: Bearer realm="mcp", error="invalid_token"` for every wrong, revoked, malformed or non-Bearer value. Repeated failures get 429 with `Retry-After` (5 per key id per minute, doubling up to 300 s; more than 30 unknown values per minute, 60 s). An unreadable key file gives 503. No key configured means every `/mcp` call is 401; the server logs how to create one.
- Log redaction: `serve` installs a filter that replaces `gdr_…` keys and text after `Bearer ` in every log line.
- `deploy/mcp-gdrive-rag.service`: systemd user unit for running directly on the host (venv, `127.0.0.1:8765`, `Restart=on-failure`), with README steps ("Cách chạy thứ hai").
- Release workflow (`.github/workflows/release.yml`): after CI passes on a push to `main`, it reads the version from `pyproject.toml` and, if tag `vX.Y.Z` does not exist yet, creates it on the tested commit and publishes a GitHub release with that version's CHANGELOG section (`scripts/release_notes.py`). Existing tags are skipped; it can also be run by hand from the Actions tab.

### Changed

- `GDRAG_ALLOWED_HOSTS`: an entry without a port (such as `mcp.example.com`, the Host a tunnel or reverse proxy sends) is documented to match that exact Host, entries are lowercased, and each entry also allows its `https://` origin. `.env.example` lists the variable.
- README "Kết nối với agent": create a key per agent and pass it as `Authorization: Bearer` (Claude Code `--header`; Codex `bearer_token_env_var` with a 0600 env file sourced by the shell profile; Antigravity `headers` in `mcp_config.json`), plus a table for 401, 421, 429, 400 and 503. CLAUDE.md documents the key design; the rule against printing secrets has one exception, `key create`.
- Upgrade note: an agent connected without a key before 0.6.0 now gets 401 until it is given a key.
- README: the Codex setup is confirmed working on the VPS.
- Project renamed from `google-drive-rag` to `mcp-gdrive-rag`: package name, MCP server name (`initialize` `serverInfo.name`), Docker image (`mcp-gdrive-rag:local`), and the README paths and suggested MCP client registration name. The CLI `gdrive-rag`, the module `gdrive_rag`, the compose service `gdrive-rag`, the data dir and the `GDRAG_*` variables are unchanged. `docker-compose.yml` now sets the project name (`name: mcp-gdrive-rag`, so names no longer depend on the folder) and pins the data volume to its old name `google-drive-rag_gdrive-rag-data`, so an existing index is reused (Compose prints a warning that the volume was created for project `google-drive-rag`; it is harmless). Upgrading an old install needs one step first: `docker compose -p google-drive-rag down` (without `-v`) frees port 8765 held by the old container. README has a new section for it.

## [0.5.0] - 2026-11-21

Tóm tắt: công cụ `read` nhận thêm `source`, nên agent chỉ đọc được tài liệu thuộc đúng nguồn nó đã tìm. README giờ hướng dẫn kết nối cho Claude Code, Codex và Antigravity, và lời văn không còn gắn riêng với Claude. Không có thay đổi cơ sở dữ liệu, không đọc lại tệp và không tính lại dữ liệu ý nghĩa.

### Added

- `read` (MCP tool, `Service.read`) takes an optional `source` (id, name or link, as in `search`). The document must belong to that source, otherwise it is refused with `document <id> is not in source <source>` (the same words for an unknown or ignored document, so nothing leaks about IDs outside the source), so a client confined to one source cannot read a document that left it but is still indexed through another. Without `source` nothing changes. New CLI command `gdrive-rag read <id> [--source S]`.

### Changed

- Docs: setup for three MCP clients (Claude Code, OpenAI Codex, Google Antigravity) in README "Kết nối với agent", including the SSH tunnel for an agent on another computer; README, package description, `.env.example` and `docker-compose.yml` comments are agent-neutral. No behaviour change.

## [0.4.0] - 2026-11-19

Tóm tắt: thêm nguồn là thư mục trên chính VPS (`local:`), thêm quy tắc `ignore` để loại thư mục hoặc tệp khỏi chỉ mục, ba công cụ nguồn (`add_source`, `remove_source`, `set_path_rules`) luôn có không cần `GDRAG_ADMIN_TOOLS`, và sửa các lỗi an toàn của bản 0.3.0. Cập nhật thêm migration 5 mà không đọc lại tệp nào và không tính lại dữ liệu ý nghĩa.

### Added

- Local folder sources: a folder of the server, mounted read-only as `/local` (`GDRAG_LOCAL_HOST_DIR` in `.env`, default `./local` next to `docker-compose.yml`; the container reads it through the env-only `GDRAG_LOCAL_ROOT`, set to `/local` by the Dockerfile).
  - Add with `add_source local:<path inside it>` (an absolute path inside the root also works) or `gdrive-rag source add local:<path>`. IDs are `local:<relative path>` and the root is `local:.`; reading, scopes and `list_folders` work as for Drive.
  - Names starting with `.` and `~$` lock files are ignored. Symlinks are followed inside the root; one that leaves the root, points to a folder, a hidden file or a file the same source already lists, or is broken, is listed as skipped with a reason.
  - The service's data folder and secrets folder are never read, even when they sit inside the mounted folder, and a file that looks like a private key or a Google token is refused at download. Names are matched in Unicode NFC, so Vietnamese names copied from a Mac are found as typed.
  - A source folder that suddenly lists nothing while it holds documents (an unplugged disk) deletes nothing.
  - A missing, unreadable or empty root, or a mount that disappears mid-sync, deletes nothing. A source path that is gone while the root is fine clears that source.
  - Each source uses the backend of its kind, so a Google or a local failure stops only its own side. `GDRAG_DRIVE_LINKS` may hold `local:` entries. `sync_status.local_folder` shows `configured`, `ok` and `error`.
  - A renamed file is read again but, with the same chunk text, not embedded again (a scanned PDF is OCR'd again). Files must be readable by uid 10001 (mode 644, folders 755).
- Path rule effect `ignore`: keeps files and folders out of the index. An entry is a glob, a Drive link, `id:<ID>`, `local:<path>` or a bare ID that the source already knows (any other bare value is a glob, and the preview warns about entries that match nothing); folder entries follow renames and moves. After listing and before any download, matching items are dropped and recorded as skipped (`ignored by rule: <entry>`); the next complete listing removes what was indexed, and an incomplete one or a `DriveSourceError` deletes nothing. A file ignored by any source is dropped from every source that lists it. Search and `list_folders` hide ignored items at once and `read` refuses them; a file moved out of an ignored folder is searchable again even if later listings are incomplete. The preview counts documents and folders per entry and refuses entries that would empty a source. Changing `ignore` queues a full sync; `demote` and `exclude` changes queue nothing. CLI: `source rules --ignore` (applied at the server's next sync, or run `gdrive-rag sync`).

### Changed

- `add_source`, `remove_source` and `set_path_rules` are always registered; the other seven admin tools still need `GDRAG_ADMIN_TOOLS=1`. `set_path_rules` is annotated destructive, because `ignore` removes indexed documents.
- `gdrive-rag source add` no longer stores a Drive link that Google has not confirmed; the server reads it at the next scheduled sync, or run `gdrive-rag sync`.
- MCP `set_embedding`: `base_url` and `model` are optional and keep the current value, as in the CLI.
- Demote with a full candidate pool: when demoted chunks fill the first text or vector candidates, text search runs again without them and vector candidates come from one cosine order, so other documents are not pushed out of the list.
- A demoted hit's score is capped just below the hit it was placed under. When path rules exist, hits beyond the 3-per-file cap come after all capped hits, so scores never increase down the list and a smaller `limit` is a prefix of a larger one. Without rules the order is unchanged.

### Fixed

- Shared address space (`100.64.0.0/10`: CGNAT, Tailscale, the Alibaba metadata address) is no longer treated as public; an embedding endpoint there needs `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1`. A destination is public only if it is globally routable.
- Every read-merge-write of `config.json` runs under a file lock (`<data_dir>/.config.lock`), so the CLI and the server cannot overwrite each other's changes.
- Pattern `**??` and similar names that match every path are refused as match-all patterns.

### Security

- A stored embedding key is bound to the origin (scheme, host, port) it was set for (`embedding_key_origin`). If the address later has another origin, the key is not used: search is full-text only, and `sync_status` and `status` show a warning. `GDRAG_EMBEDDING_API_KEY` is not bound. A key stored by an earlier version binds to the address in effect at first load, once; `set_embedding` without a new key is refused while a stored key is unbound.
- Schema migration 5 rebuilds `path_rules` to allow `ignore`; every row is kept, and no document, chunk or vector row is touched.

## [0.3.0] - 2026-11-15

Tóm tắt: thêm bộ công cụ quản trị từ Claude (tắt sẵn, bật bằng `GDRAG_ADMIN_TOOLS=1`), quy tắc hạ thấp hoặc ẩn tệp theo đường dẫn khi tìm, tiến độ đọc Drive trực tiếp trong `sync_status`, danh sách tệp bị bỏ qua, và tìm được ngay trong lúc nguồn mới đang được đọc lần đầu. Cập nhật không đọc lại tệp nào và không tính lại dữ liệu ý nghĩa.

### Added

- Admin MCP tools, off unless `GDRAG_ADMIN_TOOLS=1` is set in the environment: `add_source`, `remove_source`, `set_path_rules`, `google_auth_status`, `set_google_service_account`, `google_auth_start`, `google_auth_finish`, `remove_google_auth`, `set_embedding`, `remove_embedding`. Destructive ones preview first and apply only with `confirm: true`. File arguments must be names inside `GDRAG_SECRETS_DIR` (`/secrets` in Docker). Results, errors and logs never contain keys or tokens.
- CLI commands sharing the same rules: `source rules`, `auth remove`, `embedding set` / `embedding remove`, `config import-env`, `status --skipped`.
- Per-source search path rules: `demote` moves every hit of a matching file below the best hit of the next 10 other files, and `exclude` leaves the file out of search results. Demoted scores are lowered to just below the hit above them, so scores stay in order. The file stays indexed and readable by ID, and a file named in `files` is never excluded. Patterns are globs over the result `path` (`*`, `?`, `**`; an unanchored pattern matches at any depth), compared without case or accents. Each source holds at most 20 patterns per effect, each at most 100 characters. Matching runs in linear time. A pattern that matches every path (`*`, `**/*`) is refused, and so are exclude patterns that would hide every document of the source. A document held by two overlapping sources has one stored path, from the source that listed it first: an anchored pattern of the other source may not match it, and either source's exclude hides it. Set them with the `set_path_rules` tool or `gdrive-rag source rules`. `list_sources` shows them as `path_rules`, and `search --explain` shows `path_rule` and `fused_before_rules`. Rules are applied at query time only. With no rules, ranking is unchanged.
- `sync_status.sync.progress` while a sync runs (also one started from the CLI):
  - `phase`: `listing`, `extracting` or `embedding`;
  - per-source `files_done` of `files_total`;
  - `embedding.done` of `embedding.pending`.

  `last_report` is unchanged.
- Skipped files: files listed in Drive that no extractor handles are recorded per source with path, MIME type, size and reason. Examples are archives, unknown binary types, Drive shortcuts and Google Forms. `sync_status.skipped.total` and `list_sources[].skipped` give counts. `sync_status(include_skipped=true)` and `status --skipped` list the first 100.
- First-sync visibility:
  - A folder source's root folder is known as soon as the source is added.
  - Subfolders are known once listed.
  - Files are linked to their source and folders as each one is indexed during the first sync.
  - A search scoped to such a source or folder returns what is indexed so far, plus a warning such as `source 'X' is still on its first sync (N of M files indexed)`. Before, it returned an error or a silent empty result.
- `list_sources[].first_sync_done`.
- Hardened embedding endpoint checks:
  - Only https, except a literal local address with `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1`.
  - Every resolved address must be public; the check runs when the endpoint is set and on every request.
  - Requests are pinned to the checked IP and never follow redirects.
- Container memory limit `GDRAG_MEMORY_LIMIT` (default `8g`).

### Changed

- Schema migration 4 is additive: `sources.first_synced_at`, `path_rules` and `skipped_files`. Sources that already synced are marked first-synced. No document, chunk or vector row is touched.
- `gdrive-rag setup --yes` no longer copies `.env` values into `config.json`; use `gdrive-rag config import-env`.
- A source listed in `GDRAG_DRIVE_LINKS` cannot be removed with `source remove`, because it would come back at the next start.

## [0.2.0] - 2026-11-14

### Added

- MCP tool `sync_now` for an on-demand background sync, limited to one request per minute.

### Changed

- Ranking: weighted reciprocal-rank fusion of full-text, vector, title and phrase signals, tuned on real data.

## [0.1.1] - 2026-11-14

### Changed

- OCR uses Tesseract 5 with Vietnamese and English data.
- CI covers lint, types and tests on Python 3.12 and 3.13, plus an x86_64 Docker build.

## [0.1.0] - 2026-11-14

- First release: an MCP server and a background sync over Google Drive, with hybrid search, folder and file scopes, and Docker packaging.
