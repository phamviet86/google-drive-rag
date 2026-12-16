# Tra cứu cấu hình

Trang này liệt kê mọi biến `GDRAG_*` của mcp-gdrive-rag, giá trị mặc định, ý nghĩa, và nơi dịch vụ lưu dữ liệu. Cách cài và cách dùng nằm trong [README.md](../README.md).

## Mục lục

- [Thiết lập lấy từ đâu](#thiết-lập-lấy-từ-đâu)
- [Tệp khóa bí mật](#tệp-khóa-bí-mật)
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
- Với Docker, biến môi trường đến từ tệp `.env` cạnh `compose.yaml` (mẫu: `.env.example`). Với cách chạy thứ hai, chúng đến từ `~/.config/mcp-gdrive-rag/service.env`, cộng các biến `GDRAG_DATA_DIR`, `GDRAG_SECRETS_DIR` và `GDRAG_CACHE_DIR` ghi sẵn trong tệp dịch vụ systemd. Một biến để trống được coi như không đặt.
- Khóa bí mật không bao giờ là biến môi trường: chúng là tệp ([Tệp khóa bí mật](#tệp-khóa-bí-mật)).
- Lệnh `setup`, các lệnh quản trị (`source`, `auth`, `embedding`, `config import-env`) và công cụ quản trị ghi vào `config.json`. Chúng từ chối thay đổi mà một biến môi trường đặt giá trị khác, và nói tên biến đó.
- `GDRAG_GOOGLE_AUTH` có giá trị, hoặc tệp khóa `google-credentials` có nội dung, thì khóa quyền Google: `setup`, `auth remove`, `auth google` kèm tệp và các công cụ Google đều từ chối đổi. Riêng khi tệp `google-credentials` là tệp OAuth "Desktop app" và không đặt `GDRAG_GOOGLE_AUTH`, `auth google` (không kèm tham số) vẫn đăng nhập bằng chính tệp đó. Muốn bỏ khóa này, làm trống tệp (hoặc xóa dòng `GDRAG_GOOGLE_AUTH`) rồi khởi động lại dịch vụ.
- `setup --yes` dùng giá trị của môi trường nhưng không chép chúng vào `config.json`; `config import-env` chép chúng và liệt kê các dòng `.env` có thể để trống. Tệp khóa không bao giờ bị chép.
- `sync_status` (lệnh `status`), mục `settings_from`, cho biết mỗi mục lấy từ `environment (GDRAG_…)`, `secret file (<tên tệp>)`, `stored` hay `default`, không bao giờ in giá trị.

## Tệp khóa bí mật

Dịch vụ đọc hai tệp khóa, mỗi tệp một giá trị. Tệp trống nghĩa là chưa đặt. Cả hai tệp phải có, kể cả khi trống, vì Docker và systemd từ chối khởi động khi thiếu tệp.

| Tệp | Nội dung |
| --- | --- |
| `embedding-api-key` | Khóa API của dịch vụ tính dữ liệu ý nghĩa (embedding). Tệp trống thì dịch vụ dùng khóa đã lưu bằng lệnh hoặc công cụ, nếu có; không có khóa nào thì chỉ tìm theo từ. Khóa trong tệp không bị gắn với một địa chỉ, nhưng khi tệp có khóa thì không đổi được khóa, không xóa được khóa và không đổi được sang máy chủ khác bằng lệnh hay công cụ (làm trống tệp rồi khởi động lại trước). "Máy chủ khác" nghĩa là khác giao thức, tên máy hoặc cổng; chỉ đổi phần đường dẫn của địa chỉ thì vẫn được. Không bao giờ chép vào `config.json` |
| `google-credentials` | Tệp JSON quyền Google. Tệp tài khoản dịch vụ được dùng ngay (`google_auth` tự là `service_account` khi không đặt `GDRAG_GOOGLE_AUTH`); tệp OAuth "Desktop app" được dùng để đăng nhập bằng `auth google`, và mã đăng nhập (`token.json`) lưu trong thư mục dữ liệu. Dịch vụ đọc tệp tại chỗ, không chép |

Dịch vụ tìm mỗi tệp theo thứ tự sau và dùng chỗ đầu tiên có tệp không trống:

1. Biến `GDRAG_EMBEDDING_API_KEY_FILE` hoặc `GDRAG_GOOGLE_CREDENTIALS_FILE`, nếu đặt: đường dẫn này là chỗ duy nhất được xem.
2. `$CREDENTIALS_DIRECTORY/<tên tệp>`: systemd đặt biến này khi tệp dịch vụ có `LoadCredential=`.
3. `GDRAG_SECRETS_DIR/<tên tệp>`: `/run/secrets` trong Docker (Compose secrets), `~/.config/mcp-gdrive-rag/secrets` với cách chạy thứ hai.

Hai biến cũ `GDRAG_EMBEDDING_API_KEY` và `GDRAG_GOOGLE_CREDENTIALS` không còn được đọc: nếu còn trong `.env`, nhật ký có cảnh báo và giá trị bị bỏ qua. Tệp không đọc được (sai chủ hoặc sai quyền) cũng được báo trong nhật ký.

## Tìm kiếm theo ý nghĩa

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_EMBEDDING_BASE_URL` | `https://openrouter.ai/api/v1` | Địa chỉ API kiểu OpenAI. Phải là `https://` tới máy công khai, trừ khi bật `GDRAG_ALLOW_LOCAL_EMBEDDINGS` |
| `GDRAG_EMBEDDING_MODEL` | `qwen/qwen3-embedding-8b` | Tên model embedding |
| `GDRAG_EMBEDDING_DIMENSIONS` | `1024` | Số chiều vector giữ lại, từ 32 đến 8192. Đổi giá trị này (hoặc đổi địa chỉ, model) làm dịch vụ xóa vector cũ và tính lại; trong lúc đó chỉ tìm theo từ |
| `GDRAG_ALLOW_LOCAL_EMBEDDINGS` | tắt | `1`, `true`, `yes` hoặc `on` cho phép máy embedding trên chính VPS hoặc mạng nội bộ, kể cả địa chỉ Tailscale và CGNAT `100.64.0.0/10`. `http://` thường chỉ được dùng với địa chỉ số như `http://192.168.1.5:8080/v1` |

Khóa lưu bằng lệnh hoặc công cụ gắn với địa chỉ nó được tạo cho (`scheme://host:port`). Nếu địa chỉ đang dùng khác đi, khóa đó không được gửi, dịch vụ chỉ tìm theo từ, và `status` có cảnh báo ở `embeddings.warning`.

## Quyền Google và nguồn

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_GOOGLE_AUTH` | `none` | Cách đọc Drive: `none`, `service_account` hoặc `oauth`. Thường không cần đặt, vì `setup` và `auth google` tự ghi |
| `GDRAG_DRIVE_LINKS` | trống | Link Drive hoặc `local:<đường dẫn>`, ngăn cách bằng dấu cách hoặc dấu phẩy (trong `service.env` của cách chạy thứ hai chỉ dùng dấu phẩy, vì lệnh tắt `gdrive-rag` đọc tệp đó bằng shell). Được thêm làm nguồn mỗi lần khởi động; nguồn ghi ở đây không bỏ được bằng lệnh hay công cụ |

## Đọc tài liệu và lịch đọc

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_SYNC_INTERVAL_MINUTES` | `15` | Bao nhiêu phút kiểm tra nguồn một lần; tối thiểu 1 |
| `GDRAG_OCR_LANGS` | `vie+eng` | Ngôn ngữ đọc bản scan, là mã Tesseract nối bằng `+`. Mỗi mã cần gói `tesseract-ocr-<mã>` trong `Dockerfile` (hoặc cài bằng `apt-get` với cách chạy thứ hai) |
| `GDRAG_OCR` | bật | `0`, `false`, `no` hoặc `off` tắt việc nhận dạng chữ trong bản scan và ảnh |

## Máy chủ và mạng

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_HOST` | `127.0.0.1`; `0.0.0.0` trong Docker | Địa chỉ mà `gdrive-rag serve` nghe; cờ `serve --host` thắng biến này. Để trống nghĩa là không đặt. Với Docker, đừng đặt trong `.env`: container phải nghe `0.0.0.0` thì cổng mà `compose.yaml` mở ra `127.0.0.1:8765` của VPS mới nhận được kết nối. Với cách chạy thứ hai, tệp dịch vụ systemd truyền sẵn `--host 127.0.0.1`, nên giá trị trong `service.env` không có tác dụng |
| `GDRAG_PORT` | `8765` | Cổng mà `gdrive-rag serve` nghe; cờ `serve --port` thắng biến này. Để trống nghĩa là không đặt; giá trị không phải số từ 0 đến 65535 chỉ làm `serve` dừng với lỗi, các lệnh khác vẫn chạy. Với Docker, giá trị sai làm container khởi động lại liên tục cho đến khi bạn sửa `.env` và chạy `sudo docker compose up -d`, nên đừng đặt trong `.env`: cổng mở trên VPS và kiểm tra sức khỏe của container cố định ở 8765 (khi thử, đặt `18765` làm container báo `unhealthy` và `curl` không kết nối được). Với cách chạy thứ hai, tệp dịch vụ truyền sẵn `--port 8765`, nên giá trị trong `service.env` không có tác dụng |
| `GDRAG_ALLOWED_HOSTS` | trống | Tên máy (Host) thêm vào `127.0.0.1`, `localhost` và `[::1]`, ngăn cách bằng dấu phẩy, viết thường. `ten.mien` chỉ khớp đúng Host đó không kèm cổng (tên mà đường hầm hay proxy gửi tới); `ten.mien:*` khớp mọi cổng. Mỗi mục cũng cho phép nguồn gốc (Origin) `http://` và `https://` của nó |

Muốn Docker mở cổng khác trên VPS, tạo tệp `compose.override.yaml` cạnh `compose.yaml` (đã thử với cổng 18765), rồi chạy `sudo docker compose up -d`. Dòng `!override` thay danh sách cổng của `compose.yaml` thay vì thêm vào, và cần Docker Compose 2.24.4 trở lên (kiểm tra bằng `docker compose version`). Địa chỉ của agent và lệnh `curl` đổi theo cổng mới.

```yaml
services:
  gdrive-rag:
    ports: !override
      - "127.0.0.1:18765:8765"
```

## Thư mục và công cụ quản trị

Các biến dưới đây chỉ đọc từ môi trường, không bao giờ từ `config.json`.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_DATA_DIR` | `$XDG_DATA_HOME/mcp-gdrive-rag`, tức `~/.local/share/mcp-gdrive-rag` khi `XDG_DATA_HOME` không đặt; `/data` trong Docker | Thư mục dữ liệu. Tham số `--data-dir` của lệnh thắng biến này |
| `GDRAG_SECRETS_DIR` | `$XDG_CONFIG_HOME/mcp-gdrive-rag/secrets`, tức `~/.config/mcp-gdrive-rag/secrets`; `/run/secrets` trong Docker | Thư mục tệp khóa ([Tệp khóa bí mật](#tệp-khóa-bí-mật)); công cụ quản trị cũng chỉ nhận tên tệp nằm trong đó. Nguồn `local:` không bao giờ đọc thư mục này |
| `GDRAG_EMBEDDING_API_KEY_FILE`, `GDRAG_GOOGLE_CREDENTIALS_FILE` | không có | Đường dẫn riêng cho một tệp khóa, thay cho thư mục trên. Chỉ chứa đường dẫn, không bao giờ chứa khóa |
| `GDRAG_CACHE_DIR` | `$XDG_CACHE_HOME/mcp-gdrive-rag`, tức `~/.cache/mcp-gdrive-rag`; `/cache` trong Docker | Bộ nhớ đệm: thư mục `work/` giữ tệp tạm khi đọc tài liệu (bản tải về, bản chép cho LibreOffice). Xóa lúc nào cũng được khi dịch vụ dừng; không cần sao lưu |
| `GDRAG_LOCAL_ROOT` | không có; `/local` trong Docker | Thư mục gốc cho nguồn `local:`. Không đặt thì không có nguồn `local:`. Bị từ chối (không nguồn `local:` nào chạy, không xóa gì) khi đường dẫn thật của nó, sau khi đi theo liên kết, là `/`, thư mục nhà, hoặc trùng, chứa hay nằm trong thư mục dữ liệu, `GDRAG_SECRETS_DIR`, `$CREDENTIALS_DIRECTORY`, `~/.mcp-gdrive-rag` (hay môi trường Python đang chạy), `$XDG_CONFIG_HOME/mcp-gdrive-rag`, `$XDG_STATE_HOME/mcp-gdrive-rag`, `$XDG_STATE_HOME/log/mcp-gdrive-rag`, `$XDG_RUNTIME_DIR/mcp-gdrive-rag` hoặc thư mục bộ nhớ đệm. Với Docker, đừng đặt biến này trong `.env`; dùng `GDRAG_LOCAL_HOST_DIR` |
| `GDRAG_ADMIN_TOOLS` | tắt | `1`, `true`, `yes` hoặc `on` bật 7 công cụ quản trị ([tools.md](tools.md#công-cụ-quản-trị)). Không công cụ nào bật được biến này |

## Chỉ dùng trong compose.yaml

Hai biến này do Docker Compose đọc từ `.env`; dịch vụ không thấy chúng.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `GDRAG_LOCAL_HOST_DIR` | `./local` | Thư mục trên VPS được gắn chỉ đọc vào `/local` trong container. Tệp cần quyền 644 và thư mục 755 để người dùng số 10001 đọc được. Dịch vụ không thấy đường dẫn này nên không tự kiểm tra được: đừng đặt nó là `/`, thư mục nhà hay một thư mục chứa `~/mcp-gdrive-rag` |
| `GDRAG_MEMORY_LIMIT` | `8g` | Trần bộ nhớ của container (ví dụ `4g`). Đặt thấp hơn RAM của VPS để chừa bộ nhớ cho hệ thống. Tiến trình có thể bị dừng khi vượt trần. Trên máy có RAM từ 8 GB trở xuống, `8g` không giới hạn được gì (khi thử, Docker hiện cả RAM của máy là trần): đặt giá trị thấp hơn RAM |

## Thiết lập chỉ lưu trong config.json

`query_instruction` (câu dẫn thêm trước câu tìm khi tính dữ liệu ý nghĩa), `chunk_chars` (mặc định 1500 ký tự mỗi đoạn) và `chunk_overlap` (mặc định 200) không có biến môi trường và không có lệnh nào ghi chúng.

## Nơi lưu dữ liệu

Dịch vụ theo bố cục MCP service layout v3: mỗi loại dữ liệu một chỗ.

| Loại | Cách chạy thứ hai (Linux, systemd) | Docker | Sao lưu |
| --- | --- | --- | --- |
| Mã và môi trường chạy | `~/.mcp-gdrive-rag/` (`.venv`, bản chép tệp dịch vụ) | `/app` trong ảnh | Không |
| Thiết lập bạn sửa | `~/.config/mcp-gdrive-rag/service.env` (thư mục 0700, tệp 0600) | `.env` cạnh `compose.yaml` | Có |
| Khóa bí mật | `~/.config/mcp-gdrive-rag/secrets/` (0700; `embedding-api-key`, `google-credentials`, mỗi tệp 0600), đưa vào dịch vụ qua `LoadCredential=` | `./secrets/` trên VPS, Compose secrets gắn ở `/run/secrets/<tên>` | Có, giữ kín |
| Dữ liệu | `~/.local/share/mcp-gdrive-rag/` (0700) | Ổ Docker `mcp-gdrive-rag-data` ở `/data` | Có, thứ chính cần sao lưu |
| Trạng thái | `~/.local/state/mcp-gdrive-rag/`: bạn tạo ở bước 3 (nếu thiếu, systemd có thể biến nó thành liên kết tới thư mục thiết lập), dịch vụ để trống | Không có | Không |
| Bộ nhớ đệm | `~/.cache/mcp-gdrive-rag/work/` | `/cache/work/` trong lớp ghi của container | Không |
| Tệp lúc chạy | `$XDG_RUNTIME_DIR/mcp-gdrive-rag/`: systemd tạo, dịch vụ để trống | Không có | Không |
| Nhật ký | journald: `journalctl --user -u mcp-gdrive-rag`; `~/.local/state/log/mcp-gdrive-rag/` để trống | Trình ghi `local` của Docker (tối đa 100 MB): `sudo docker compose logs gdrive-rag` | Không |

Trong thư mục dữ liệu:

| Đường dẫn | Nội dung |
| --- | --- |
| `index.sqlite3` | Chỉ mục: tài liệu, đoạn văn, vector |
| `config.json` | Thiết lập do lệnh và công cụ ghi, quyền 0600 |
| `google/token.json` | Mã đăng nhập Gmail do lệnh `auth google` hoặc công cụ `google_auth_finish` lấy về, quyền 0600. `service_account.json` và `client_secret.json` chỉ có khi bạn nhập tệp bằng `setup`, `auth google --service-account` hoặc `--oauth-client`, hoặc bằng công cụ quản trị |
| `api_keys.json` | Khóa của agent: mã, tên, bản băm SHA-256, thời điểm tạo, dùng lần cuối, thu hồi; quyền 0600, không bao giờ có khóa thật |
| `sync.lock`, `sync.running`, `.config.lock`, `.api_keys.lock` | Khóa tệp, đặt cạnh dữ liệu mà chúng bảo vệ |
