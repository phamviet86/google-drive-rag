# Tra cứu cấu hình

Trang này liệt kê mọi biến `GDRAG_*` của mcp-gdrive-rag, giá trị mặc định, ý nghĩa, và nơi dịch vụ lưu dữ liệu. Cách cài và cách dùng nằm trong [README.md](../README.md).

## Mục lục

- [Thiết lập lấy từ đâu](#thiết-lập-lấy-từ-đâu)
- [Tìm kiếm theo ý nghĩa](#tìm-kiếm-theo-ý-nghĩa)
- [Quyền Google và nguồn](#quyền-google-và-nguồn)
- [Đọc tài liệu và lịch đọc](#đọc-tài-liệu-và-lịch-đọc)
- [Máy chủ và mạng](#máy-chủ-và-mạng)
- [Thư mục và công cụ quản trị](#thư-mục-và-công-cụ-quản-trị)
- [Chỉ dùng trong compose.yaml](#chỉ-dùng-trong-composeyaml)
- [Thiết lập chỉ lưu trong config.json](#thiết-lập-chỉ-lưu-trong-configjson)
- [Nơi lưu dữ liệu](#nơi-lưu-dữ-liệu)

## Thiết lập lấy từ đâu

- Dịch vụ đọc thiết lập đã lưu trong `<thư mục dữ liệu>/config.json` (quyền 0600), rồi lấy biến `GDRAG_*` của môi trường đè lên. Biến môi trường luôn thắng.
- Với Docker, biến môi trường đến từ tệp `.env` cạnh `compose.yaml` (mẫu: `.env.example`). Với cách chạy thứ hai, chúng đến từ `~/.config/mcp-gdrive-rag/service.env`, cộng hai biến `GDRAG_DATA_DIR` và `GDRAG_SECRETS_DIR` ghi sẵn trong tệp dịch vụ systemd. Một biến để trống được coi như không đặt.
- Lệnh `setup`, các lệnh quản trị (`source`, `auth`, `embedding`, `config import-env`) và công cụ quản trị ghi vào `config.json`. Chúng từ chối thay đổi mà một biến môi trường đặt giá trị khác, và nói tên biến đó.
- `GDRAG_GOOGLE_AUTH` hoặc `GDRAG_GOOGLE_CREDENTIALS` có giá trị thì khóa quyền Google: `setup`, `auth google`, `auth remove` và các công cụ Google đều từ chối đổi.
- `setup --yes` dùng giá trị của môi trường nhưng không chép chúng vào `config.json`; `config import-env` chép chúng và liệt kê các dòng `.env` có thể để trống.
- `sync_status` (lệnh `status`), mục `settings_from`, cho biết mỗi mục lấy từ `environment (GDRAG_…)`, `stored` hay `default`, không bao giờ in giá trị.

## Tìm kiếm theo ý nghĩa

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_EMBEDDING_API_KEY` | trống | Khóa API của dịch vụ tính dữ liệu ý nghĩa (embedding). Trống thì chỉ tìm theo từ. Khóa đặt ở đây không bị gắn với một địa chỉ, nhưng khi nó có giá trị thì không đổi được sang địa chỉ khác bằng lệnh hay công cụ |
| `GDRAG_EMBEDDING_BASE_URL` | `https://openrouter.ai/api/v1` | Địa chỉ API kiểu OpenAI. Phải là `https://` tới máy công khai, trừ khi bật `GDRAG_ALLOW_LOCAL_EMBEDDINGS` |
| `GDRAG_EMBEDDING_MODEL` | `qwen/qwen3-embedding-8b` | Tên model embedding |
| `GDRAG_EMBEDDING_DIMENSIONS` | `1024` | Số chiều vector giữ lại, từ 32 đến 8192. Đổi giá trị này (hoặc đổi địa chỉ, model) làm dịch vụ xóa vector cũ và tính lại; trong lúc đó chỉ tìm theo từ |
| `GDRAG_ALLOW_LOCAL_EMBEDDINGS` | tắt | `1`, `true`, `yes` hoặc `on` cho phép máy embedding trên chính VPS hoặc mạng nội bộ, kể cả địa chỉ Tailscale và CGNAT `100.64.0.0/10`. `http://` thường chỉ được dùng với địa chỉ số như `http://192.168.1.5:8080/v1` |

Khóa lưu bằng lệnh hoặc công cụ gắn với địa chỉ nó được tạo cho (`scheme://host:port`). Nếu địa chỉ đang dùng khác đi, khóa đó không được gửi, dịch vụ chỉ tìm theo từ, và `status` có cảnh báo ở `embeddings.warning`.

## Quyền Google và nguồn

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_GOOGLE_CREDENTIALS` | trống | Đường dẫn tới tệp JSON quyền Google, trong container là `/secrets/google.json`. Dịch vụ đọc tệp mỗi lần khởi động: tệp tài khoản dịch vụ được dùng ngay; tệp OAuth "Desktop app" vẫn cần đăng nhập, mà khi biến này có giá trị thì `auth google` từ chối, nên với đăng nhập Gmail hãy để trống và dùng `setup` |
| `GDRAG_GOOGLE_AUTH` | `none` | Cách đọc Drive: `none`, `service_account` hoặc `oauth`. Thường không cần đặt, vì `setup` và `auth google` tự ghi |
| `GDRAG_DRIVE_LINKS` | trống | Link Drive hoặc `local:<đường dẫn>`, ngăn cách bằng dấu cách hoặc dấu phẩy. Được thêm làm nguồn mỗi lần khởi động; nguồn ghi ở đây không bỏ được bằng lệnh hay công cụ |

## Đọc tài liệu và lịch đọc

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_SYNC_INTERVAL_MINUTES` | `15` | Bao nhiêu phút kiểm tra nguồn một lần; tối thiểu 1 |
| `GDRAG_OCR_LANGS` | `vie+eng` | Ngôn ngữ đọc bản scan, là mã Tesseract nối bằng `+`. Mỗi mã cần gói `tesseract-ocr-<mã>` trong `Dockerfile` (hoặc cài bằng `apt-get` với cách chạy thứ hai) |
| `GDRAG_OCR` | bật | `0`, `false`, `no` hoặc `off` tắt việc nhận dạng chữ trong bản scan và ảnh |

## Máy chủ và mạng

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_HOST` | `127.0.0.1`; `0.0.0.0` trong Docker | Địa chỉ mà `gdrive-rag serve` nghe. Trong Docker, `compose.yaml` chỉ mở cổng ra `127.0.0.1:8765` của VPS |
| `GDRAG_PORT` | `8765` | Cổng mà `gdrive-rag serve` nghe. Cũng đặt được bằng `serve --host` và `serve --port` |
| `GDRAG_ALLOWED_HOSTS` | trống | Tên máy (Host) thêm vào `127.0.0.1`, `localhost` và `[::1]`, ngăn cách bằng dấu phẩy, viết thường. `ten.mien` chỉ khớp đúng Host đó không kèm cổng (tên mà đường hầm hay proxy gửi tới); `ten.mien:*` khớp mọi cổng. Mỗi mục cũng cho phép nguồn gốc (Origin) `http://` và `https://` của nó |

## Thư mục và công cụ quản trị

Ba biến dưới đây chỉ đọc từ môi trường, không bao giờ từ `config.json`.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_DATA_DIR` | `$XDG_DATA_HOME/mcp-gdrive-rag`, tức `~/.local/share/mcp-gdrive-rag` khi `XDG_DATA_HOME` không đặt; `/data` trong Docker | Thư mục dữ liệu. Tham số `--data-dir` của lệnh thắng biến này |
| `GDRAG_SECRETS_DIR` | không có; `/secrets` trong Docker; `~/.config/mcp-gdrive-rag/secrets` trong tệp dịch vụ systemd | Thư mục chứa tệp khóa cho công cụ quản trị. Công cụ chỉ nhận tên tệp nằm trong đó. Nguồn `local:` không bao giờ đọc thư mục này |
| `GDRAG_LOCAL_ROOT` | không có; `/local` trong Docker | Thư mục gốc cho nguồn `local:`. Không đặt thì không có nguồn `local:`. Bị từ chối (không nguồn `local:` nào chạy, không xóa gì) khi đường dẫn thật của nó, sau khi đi theo liên kết, là `/`, thư mục nhà, hoặc trùng, chứa hay nằm trong thư mục dữ liệu, `GDRAG_SECRETS_DIR`, `~/.mcp-gdrive-rag` (hay môi trường Python đang chạy), `$XDG_CONFIG_HOME/mcp-gdrive-rag` hoặc `$XDG_STATE_HOME/mcp-gdrive-rag`. Với Docker, đừng đặt biến này trong `.env`; dùng `GDRAG_LOCAL_HOST_DIR` |
| `GDRAG_ADMIN_TOOLS` | tắt | `1`, `true`, `yes` hoặc `on` bật 7 công cụ quản trị ([tools.md](tools.md#công-cụ-quản-trị)). Không công cụ nào bật được biến này |

## Chỉ dùng trong compose.yaml

Hai biến này do Docker Compose đọc từ `.env`; dịch vụ không thấy chúng.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_LOCAL_HOST_DIR` | `./local` | Thư mục trên VPS được gắn chỉ đọc vào `/local` trong container. Tệp cần quyền 644 và thư mục 755 để người dùng số 10001 đọc được. Dịch vụ không thấy đường dẫn này nên không tự kiểm tra được: đừng đặt nó là `/`, thư mục nhà hay một thư mục chứa `~/mcp-gdrive-rag` |
| `GDRAG_MEMORY_LIMIT` | `8g` | Trần bộ nhớ của container (ví dụ `4g`); một tệp quá lớn chỉ làm dịch vụ khởi động lại, không làm treo VPS |

## Thiết lập chỉ lưu trong config.json

`query_instruction` (câu dẫn thêm trước câu tìm khi tính dữ liệu ý nghĩa), `chunk_chars` (mặc định 1500 ký tự mỗi đoạn) và `chunk_overlap` (mặc định 200) không có biến môi trường và không có lệnh nào ghi chúng.

## Nơi lưu dữ liệu

| Đường dẫn | Nội dung |
| --- | --- |
| `<thư mục dữ liệu>/index.sqlite3` | Chỉ mục: tài liệu, đoạn văn, vector |
| `<thư mục dữ liệu>/config.json` | Thiết lập đã lưu, quyền 0600 |
| `<thư mục dữ liệu>/google/` | `service_account.json`, `client_secret.json`, `token.json`, quyền 0600 |
| `<thư mục dữ liệu>/api_keys.json` | Khóa của agent: mã, tên, bản băm SHA-256, thời điểm tạo, dùng lần cuối, thu hồi; quyền 0600, không bao giờ có khóa thật |
| `<thư mục dữ liệu>/sync.lock`, `sync.running` | Khóa và số tiến trình của lần đọc đang chạy |
| Ổ Docker `mcp-gdrive-rag-data` | Thư mục dữ liệu `/data` của bản Docker. Thứ chính cần sao lưu |
| `~/.local/share/mcp-gdrive-rag` | Thư mục dữ liệu của cách chạy thứ hai. Thứ chính cần sao lưu |
| `./secrets` (Docker: `/secrets`, chỉ đọc) | Tệp quyền Google và tệp khóa cho công cụ quản trị, thuộc người dùng 10001, quyền 600 |
| `~/.config/mcp-gdrive-rag/` (quyền 0700) | Cách chạy thứ hai: `service.env` (quyền 0600) và `secrets/` (quyền 0700) |
| `~/.mcp-gdrive-rag/` | Cách chạy thứ hai: môi trường Python `.venv` và bản chép tệp dịch vụ systemd; không cần sao lưu |
| Nhật ký | Docker: `sudo docker compose logs gdrive-rag`, tối đa 3 tệp 10 MB (khối `logging` trong `compose.yaml`); cách chạy thứ hai: `journalctl --user -u mcp-gdrive-rag`, journald tự xóa bớt phần cũ. Dịch vụ không ghi tệp nhật ký, nên không dùng thư mục `~/.local/state/mcp-gdrive-rag` |
