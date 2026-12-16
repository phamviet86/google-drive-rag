# mcp-gdrive-rag

mcp-gdrive-rag giúp trợ lý AI (gọi tắt là agent) như Claude Code, Codex hay Antigravity tìm và đọc tài liệu trong Google Drive của bạn, rồi trả lời kèm tên tệp, số trang và đường link Drive.

[![CI](https://github.com/phamviet86/mcp-gdrive-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/phamviet86/mcp-gdrive-rag/actions/workflows/ci.yml)

Sau khi cài, bạn chỉ cần hỏi agent, ví dụ "tìm hợp đồng thuê văn phòng năm 2025". Dịch vụ chạy trong một Docker container trên chính VPS (hoặc chạy thẳng trên VPS, không cần Docker), chỉ nhận kết nối từ VPS đó (địa chỉ `127.0.0.1`) và chỉ trả lời agent có khóa truy cập do chính dịch vụ cấp. Về kỹ thuật, đây là một máy chủ MCP chuẩn, nên agent nào biết MCP cũng dùng được.

- Đọc các thư mục, tệp hoặc bộ nhớ dùng chung (shared drive) mà bạn đưa link, và cả thư mục nằm ngay trên VPS ([Nguồn là thư mục trên VPS](#nguồn-là-thư-mục-trên-vps)).
- Hiểu Google Docs, Sheets, Slides, Word, Excel, PowerPoint (cả bản cũ `.doc`, `.xls`, `.ppt`), PDF (cả bản scan, nhờ nhận dạng chữ trong ảnh, gọi là OCR), ảnh chụp tài liệu (`.jpg`, `.png`, `.webp`), RTF, Markdown, văn bản, JSON, CSV và trang HTML.
- Đọc được chữ tiếng Việt có dấu và tiếng Anh trong bản scan và ảnh chụp; thêm ngôn ngữ khác theo [Đọc bản scan bằng ngôn ngữ khác](#đọc-bản-scan-bằng-ngôn-ngữ-khác).
- Cứ 15 phút kiểm tra nguồn một lần: tệp mới được thêm, tệp sửa được đọc lại, tệp bị xóa hoặc thôi chia sẻ thì bị bỏ khỏi chỉ mục. Chỉ mục (index) là bản sao đã sắp xếp để tìm nhanh, nằm trên VPS.
- Đọc lại ngay khi bạn nói với agent, ví dụ "Tôi vừa thêm tệp vào Drive, đọc lại Drive giúp tôi". Mỗi phút chỉ nhận một yêu cầu như vậy, và lịch 15 phút vẫn chạy như cũ.
- Tìm trong một thư mục hay vài tệp, và hạ thấp, ẩn hoặc loại hẳn những tệp bạn không muốn thấy trong kết quả.
- Chỉ đọc: dịch vụ không bao giờ sửa hay xóa gì trên Drive hay trong thư mục trên VPS.

## Mục lục

- [Yêu cầu](#yêu-cầu)
- [Cài đặt](#cài-đặt)
- [Kết nối với agent](#kết-nối-với-agent)
- [Bắt đầu nhanh](#bắt-đầu-nhanh)
- [Cách dùng](#cách-dùng)
- [Cấu hình](#cấu-hình)
- [Bảo mật](#bảo-mật)
- [Xử lý sự cố](#xử-lý-sự-cố)
- [Tài liệu](#tài-liệu)
- [Đóng góp](#đóng-góp)
- [Giấy phép](#giấy-phép)

## Yêu cầu

Trước khi cài, bạn cần:

- Một VPS Linux, đăng nhập được bằng SSH (ví dụ `ssh <tài-khoản>@<địa-chỉ-vps>`).
- Docker Engine 28.0 trở lên, có lệnh `docker compose` (bước 2 của phần cài đặt cài cả hai). Với Docker cũ hơn bản 28.0, cổng mở trên `127.0.0.1` vẫn có thể bị máy khác cùng mạng nội bộ truy cập.
- Hoặc, nếu không dùng Docker: Python 3.12 hoặc 3.13 trên Ubuntu 24.04 hay Debian 13 ([Cách chạy thứ hai](#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker)).
- Một tài khoản Google và quyền đọc Google Drive dạng tệp JSON ([Tạo quyền đọc Google Drive](#tạo-quyền-đọc-google-drive)).
- Link Google Drive của các thư mục hoặc tệp cần tìm. Mở thư mục trên Drive và chép địa chỉ trên thanh trình duyệt.
- Một agent biết MCP: Claude Code, Codex, Antigravity hoặc agent khác ([Kết nối với agent](#kết-nối-với-agent)). Agent chạy trên máy khác cũng dùng được, nhưng cần thêm một đường hầm SSH.
- Không bắt buộc: một khóa API của OpenRouter cho tìm kiếm theo ý nghĩa. Khóa API là một chuỗi bí mật để dịch vụ dùng tài khoản OpenRouter của bạn. Có khóa thì agent tìm được cả câu hỏi diễn đạt khác chữ trong tài liệu; không có khóa thì vẫn tìm theo từ, và bạn thêm khóa sau được. Tạo khóa tại trang **Keys** của OpenRouter (`openrouter.ai/settings/keys`).

Trong các lệnh của hướng dẫn này, thay phần trong dấu `< >` bằng giá trị của bạn, bỏ luôn hai dấu đó.

## Cài đặt

Cách cài chính là Docker: làm lần lượt [Tạo quyền đọc Google Drive](#tạo-quyền-đọc-google-drive), [Cài bằng Docker](#cài-bằng-docker), rồi [Kết nối với agent](#kết-nối-với-agent). Nếu không dùng Docker, thay bước giữa bằng [Cách chạy thứ hai](#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker).

### Tạo quyền đọc Google Drive

Có hai cách. Trên VPS nên dùng cách 1, vì nó không hết hạn và không cần đăng nhập lại.

#### Cách 1: tài khoản dịch vụ (khuyên dùng)

Tài khoản dịch vụ (service account) là một "người dùng máy" có địa chỉ email riêng. Bạn chia sẻ thư mục cho email đó giống như chia sẻ cho đồng nghiệp.

1. Mở `console.cloud.google.com`, đăng nhập bằng Gmail của bạn và tạo một dự án mới, ví dụ tên `drive-rag`.
2. Vào **APIs & Services** > **Library**, tìm **Google Drive API** và nhấn **Enable**.
3. Vào **IAM & Admin** > **Service Accounts**, nhấn **Create service account**, đặt tên `drive-reader`, rồi nhấn **Done**. Không cần cấp vai trò nào.
4. Mở tài khoản vừa tạo, chọn thẻ **Keys** > **Add key** > **Create new key** > **JSON**.

   Kết quả: trình duyệt tải về một tệp `.json`. Đây là chìa khóa bí mật, đừng gửi cho ai.

5. Chép địa chỉ email của tài khoản dịch vụ (dạng `drive-reader@drive-rag-123.iam.gserviceaccount.com`).
6. Trên Google Drive, chia sẻ từng thư mục cần tìm cho email đó với quyền **Người xem** (Viewer).

#### Cách 2: đăng nhập Gmail (OAuth)

Dùng khi bạn không muốn chia sẻ thư mục cho tài khoản dịch vụ.

1. Trong cùng dự án Google Cloud, bật **Google Drive API** như bước 2 của cách 1.
2. Vào **Google Auth Platform**, điền tên ứng dụng và email của bạn, chọn đối tượng **External**, rồi thêm Gmail của bạn vào danh sách **Test users**.
3. Vào **Clients** > **Create client**, chọn loại **Desktop app**, rồi tải tệp JSON về.

Khi ứng dụng còn ở trạng thái **Testing**, Google cho quyền đăng nhập hết hạn sau 7 ngày. Khi đó dịch vụ báo lỗi đăng nhập và bạn phải chạy lại lệnh `auth google` ([Việc thường ngày](#việc-thường-ngày)). Muốn tránh, hãy dùng cách 1.

### Cài bằng Docker

Các lệnh chạy trên VPS dùng thư mục `~/mcp-gdrive-rag`. Nếu thư mục mã nguồn bạn tải về có tên khác, hãy đổi tên nó thành `mcp-gdrive-rag` trước bước 1.

1. Chép thư mục mã nguồn lên VPS. Trên máy của bạn, chạy:

   ```bash
   scp -r mcp-gdrive-rag <tài-khoản>@<địa-chỉ-vps>:~/
   ```

   Kết quả: trên VPS có thư mục `~/mcp-gdrive-rag`.

2. Đăng nhập VPS và cài Docker (bỏ qua nếu đã có Docker 28.0 trở lên):

   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   ```

   Kết quả: lệnh `docker --version` in ra số phiên bản.

3. Chép tệp JSON quyền Google lên VPS vào thư mục `secrets`, với đúng tên `google-credentials`. Trên máy của bạn, chạy:

   ```bash
   ssh <tài-khoản>@<địa-chỉ-vps> 'mkdir -p ~/mcp-gdrive-rag/secrets'
   scp <tệp-đã-tải>.json <tài-khoản>@<địa-chỉ-vps>:~/mcp-gdrive-rag/secrets/google-credentials
   ```

4. Trên VPS, ghi khóa OpenRouter vào tệp `secrets/embedding-api-key` (bỏ qua dòng `read` nếu chỉ cần tìm theo từ: tệp trống nghĩa là chưa có khóa), rồi giao cả hai tệp cho dịch vụ (người dùng số 10001 trong container) và khóa lại để người khác không đọc được:

   ```bash
   cd ~/mcp-gdrive-rag
   touch secrets/embedding-api-key secrets/google-credentials
   read -rs KEY && printf '%s\n' "$KEY" > secrets/embedding-api-key; unset KEY
   sudo chown -R 10001:10001 secrets && sudo chmod 700 secrets && sudo chmod 600 secrets/*
   ```

   Dòng `read` chờ bạn dán khóa rồi nhấn Enter; ký tự dán vào không hiện ra và không vào lịch sử lệnh. Cả hai tệp phải có, kể cả khi trống: thiếu một tệp thì container không khởi động. Khóa bí mật chỉ nằm trong các tệp này, không bao giờ trong `.env`; Docker đưa chúng vào container ở `/run/secrets`.

5. Dựng và chạy dịch vụ. Lần đầu mất khoảng 5 đến 15 phút vì phải tải LibreOffice và bộ nhận dạng chữ:

   ```bash
   sudo docker compose up -d --build
   ```

   Kết quả: dòng cuối báo container `mcp-gdrive-rag-gdrive-rag-1` đã **Started**.

6. Trả lời ba câu hỏi cài đặt:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag setup
   ```

   - Câu 1: nhấn Enter ba lần. Khóa đã nằm trong tệp `secrets/embedding-api-key`, địa chỉ API và model giữ giá trị gợi ý.
   - Câu 2: nhấn Enter. Tệp `secrets/google-credentials` đã đủ: tài khoản dịch vụ được dùng ngay.
   - Câu 3: dán từng link Drive, mỗi link một dòng, rồi nhấn Enter ở dòng trống để kết thúc.

   Nếu tệp `google-credentials` là tệp đăng nhập Gmail (OAuth "Desktop app"), đăng nhập một lần:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag auth google
   ```

   Màn hình hiện một địa chỉ dài. Mở địa chỉ đó trên máy tính của bạn, đăng nhập và nhấn **Allow**. Trình duyệt sẽ báo không mở được trang `localhost`, đó là bình thường. Chép toàn bộ địa chỉ trên thanh trình duyệt và dán vào VPS.

   Kết quả: màn hình liệt kê các nguồn đã thêm với tên thư mục Drive.

7. Bắt đầu đọc Drive ngay, không chờ 15 phút:

   ```bash
   sudo docker compose restart gdrive-rag
   ```

   Kết quả: `curl http://127.0.0.1:8765/healthz` in ra `{"ok":true}`.

8. Tạo khóa truy cập cho agent và kết nối agent theo [Kết nối với agent](#kết-nối-với-agent).

Không muốn trả lời câu hỏi ở bước 6? Chép `.env.example` thành `.env`, điền `GDRAG_DRIVE_LINKS`, rồi chạy lại bước 5. `.env` chỉ giữ thiết lập, không bao giờ giữ khóa. Ý nghĩa từng dòng của `.env` nằm trong [docs/configuration.md](docs/configuration.md).

Bản Docker để mỗi loại dữ liệu ở một chỗ:

| Chỗ | Chứa gì | Có cần sao lưu |
| --- | --- | --- |
| `~/mcp-gdrive-rag` | Mã nguồn, `compose.yaml`, `.env` (chỉ thiết lập) | Giữ `.env` |
| `~/mcp-gdrive-rag/secrets` | `embedding-api-key`, `google-credentials`; container đọc ở `/run/secrets` | Có, giữ kín |
| Ổ Docker `mcp-gdrive-rag-data` (`/data`) | Chỉ mục, thiết lập do lệnh ghi, mã đăng nhập Gmail, khóa của agent (chỉ bản băm) | Có, đây là thứ chính cần sao lưu |
| `/cache` trong container | Tệp tạm khi đọc tài liệu; mất khi dựng lại container, không sao | Không |
| `~/mcp-gdrive-rag/local` (hoặc `GDRAG_LOCAL_HOST_DIR`) | Tài liệu của bạn cho nguồn `local:`, gắn chỉ đọc ở `/local` | Theo cách bạn vẫn sao lưu tài liệu |

Nhật ký: `sudo docker compose logs gdrive-rag`. Docker giữ nó bằng trình ghi `local`, tự xoay vòng, tối đa 100 MB.

### Cách chạy thứ hai: chạy thẳng trên VPS, không dùng Docker

Cách chính vẫn là Docker. Cách này dành cho khi bạn không muốn hoặc không dùng được Docker: dịch vụ chạy như một chương trình bình thường của tài khoản bạn (không phải `root`), do systemd tự bật khi VPS khởi động và tự chạy lại khi bị lỗi.

> [!WARNING]
> Chỉ chạy một trong hai cách. Cả hai cùng dùng cổng `127.0.0.1:8765`, nên chạy cùng lúc thì cách bật sau báo lỗi cổng đã bị chiếm. Hai cách cũng không dùng chung chỉ mục và khóa: Docker giữ chỉ mục trong ổ Docker `mcp-gdrive-rag-data`, còn cách này giữ trong thư mục `~/.local/share/mcp-gdrive-rag`. Chuyển sang cách này nghĩa là dịch vụ đọc lại Drive từ đầu, và bạn phải tạo lại khóa cho agent. Trước khi chuyển, dừng Docker bằng `sudo docker compose down` (không thêm `-v`, để giữ chỉ mục cũ phòng khi quay lại), rồi cài cách này từ đầu. Chuyển ngược lại cũng làm như vậy. Nếu dùng nguồn là thư mục trên VPS, trỏ cách mới vào đúng thư mục đó: tài liệu giữ nguyên mã `local:...` như trước, nhưng chỉ mục không tự chuyển sang, nên lần đọc đầu vẫn đọc lại mọi tệp.

Cách này dùng các thư mục sau, mỗi thư mục một việc:

| Thư mục | Chứa gì | Có cần sao lưu |
| --- | --- | --- |
| `~/mcp-gdrive-rag` | Mã nguồn, chỉ dùng để cài và cập nhật; dịch vụ không ghi gì vào đây | Không |
| `~/.mcp-gdrive-rag` | Môi trường Python (`.venv`) và bản chép tệp dịch vụ systemd; dựng lại được bất cứ lúc nào | Không |
| `~/.config/mcp-gdrive-rag` | Thiết lập bạn tự sửa (`service.env`, không chứa khóa) | Có |
| `~/.config/mcp-gdrive-rag/secrets` | `embedding-api-key` và `google-credentials`; systemd đưa chúng cho dịch vụ | Có, giữ kín |
| `~/.local/share/mcp-gdrive-rag` | Chỉ mục, thiết lập do lệnh ghi, mã đăng nhập Gmail, khóa của agent (chỉ bản băm) | Có, đây là thứ chính cần sao lưu |
| `~/.cache/mcp-gdrive-rag` | Tệp tạm khi đọc tài liệu; xóa lúc nào cũng được | Không |
| `~/.local/state/mcp-gdrive-rag`, `~/.local/state/log/mcp-gdrive-rag` | systemd tạo sẵn; dịch vụ hiện để trống | Không |

Nhật ký không nằm trong thư mục nào: systemd giữ nó và tự xóa bớt phần cũ, xem bằng `journalctl --user -u mcp-gdrive-rag`. Dịch vụ không ghi tệp nhật ký. Nếu bạn dùng nguồn là thư mục trên VPS, thư mục gốc đó không được là `/`, không được là chính thư mục nhà (`~`), không được chứa và không được nằm trong các thư mục trên; nếu vậy dịch vụ từ chối mọi nguồn `local:` và báo lỗi trong `sync_status`.

1. Chép thư mục mã nguồn lên VPS như bước 1 của [Cài bằng Docker](#cài-bằng-docker).
2. Cài Python và các chương trình đọc tệp mà bản Docker vẫn cài sẵn. Trên Ubuntu 24.04:

   ```bash
   sudo apt-get update
   sudo apt-get install -y --no-install-recommends python3.12-venv \
     libreoffice-writer-nogui libreoffice-calc-nogui libreoffice-impress-nogui \
     tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng fonts-dejavu-core
   ```

   Trên Debian 13, gói Python có tên `python3.13-venv`, và các lệnh dưới đây dùng `python3.13` thay cho `python3.12`.

3. Tạo ba thư mục còn lại với quyền đúng (chỉ tài khoản của bạn đọc được thư mục thiết lập và thư mục khóa):

   ```bash
   mkdir -p ~/.mcp-gdrive-rag ~/.local/share/mcp-gdrive-rag
   mkdir -p -m 700 ~/.config/mcp-gdrive-rag ~/.config/mcp-gdrive-rag/secrets
   chmod 700 ~/.config/mcp-gdrive-rag ~/.config/mcp-gdrive-rag/secrets ~/.local/share/mcp-gdrive-rag
   ```

4. Cài dịch vụ vào `~/.mcp-gdrive-rag`:

   ```bash
   python3.12 -m venv ~/.mcp-gdrive-rag/.venv
   ~/.mcp-gdrive-rag/.venv/bin/pip install ~/mcp-gdrive-rag
   ```

   Kết quả: có tệp `~/.mcp-gdrive-rag/.venv/bin/gdrive-rag`.

5. Kiểm tra bộ nhận dạng chữ đọc được tiếng Việt:

   ```bash
   ~/.mcp-gdrive-rag/.venv/bin/python -m gdrive_rag.ocr
   ```

   Kết quả: màn hình in lại một dòng tiếng Việt có dấu đọc được từ ảnh thử. Nếu thấy `OCR self-test failed`, xem lại bước 2.

6. Chép tệp JSON quyền Google vào thư mục khóa, với đúng tên `google-credentials`. Trên máy của bạn, chạy:

   ```bash
   scp <tệp-đã-tải>.json <tài-khoản>@<địa-chỉ-vps>:~/.config/mcp-gdrive-rag/secrets/google-credentials
   ```

   Rồi trên VPS, ghi khóa OpenRouter vào tệp `embedding-api-key` (bỏ qua dòng `read` nếu chỉ cần tìm theo từ) và khóa hai tệp lại cho riêng tài khoản của bạn (không cần `chown 10001` như bản Docker):

   ```bash
   cd ~/.config/mcp-gdrive-rag/secrets
   touch embedding-api-key google-credentials
   read -rs KEY && printf '%s\n' "$KEY" > embedding-api-key; unset KEY
   chmod 600 embedding-api-key google-credentials
   cd
   ```

   Cả hai tệp phải có, kể cả khi trống: systemd đọc chúng lúc bật dịch vụ.

7. Thêm link Drive bằng câu hỏi cài đặt như bước 6 của cách Docker (nhấn Enter ở câu 1 và câu 2):

   ```bash
   ~/.mcp-gdrive-rag/.venv/bin/gdrive-rag setup
   ```

   Lệnh tự ghi thiết lập và chỉ mục vào `~/.local/share/mcp-gdrive-rag`. Nếu tệp `google-credentials` là tệp đăng nhập Gmail, đăng nhập một lần sau bước 10 bằng `gdrive-rag auth google`.

8. Tạo tệp thiết lập `service.env`, dù để trống, và khóa nó lại:

   ```bash
   touch ~/.config/mcp-gdrive-rag/service.env
   chmod 600 ~/.config/mcp-gdrive-rag/service.env
   ```

   Tùy chọn: ghi vào tệp này các thiết lập thêm (thư mục trên VPS dùng làm nguồn, công cụ quản trị), mỗi dòng một giá trị, cùng tên biến như `.env.example`. Không ghi khóa vào đây: khóa nằm trong thư mục `secrets`. Với cách này, thư mục cho nguồn `local:` phải ghi rõ đường dẫn thật trên VPS (bản Docker dùng `GDRAG_LOCAL_HOST_DIR` thay cho nó):

   ```text
   GDRAG_LOCAL_ROOT=/home/<tài-khoản>/tai-lieu
   ```

   Đường dẫn thư mục dữ liệu, thư mục khóa và thư mục bộ nhớ đệm đã ghi sẵn trong tệp dịch vụ systemd, không cần đặt ở đây.

9. Cài dịch vụ systemd cho tài khoản của bạn:

   ```bash
   cp ~/mcp-gdrive-rag/deploy/mcp-gdrive-rag.service ~/.mcp-gdrive-rag/
   systemctl --user link ~/.mcp-gdrive-rag/mcp-gdrive-rag.service
   systemctl --user daemon-reload
   systemctl --user enable --now mcp-gdrive-rag
   sudo loginctl enable-linger "$USER"
   ```

   Lệnh cuối chỉ cần chạy một lần: nó cho dịch vụ tự bật khi VPS khởi động và vẫn chạy sau khi bạn thoát SSH.

   Kết quả: `curl http://127.0.0.1:8765/healthz` in ra `{"ok":true}`, và `journalctl --user -u mcp-gdrive-rag -n 20` có dòng `secret files: embedding-api-key set, ...`.

   Nếu dịch vụ không bật và `systemctl --user status mcp-gdrive-rag` báo lỗi `credentials`, systemd trên VPS không cho tệp dịch vụ của tài khoản thường dùng `LoadCredential=`. Xóa hai dòng `LoadCredential=` trong `~/.mcp-gdrive-rag/mcp-gdrive-rag.service`, chạy `systemctl --user daemon-reload` rồi `systemctl --user restart mcp-gdrive-rag`: dịch vụ đọc thẳng hai tệp trong thư mục `secrets`.

10. Tạo lệnh tắt `gdrive-rag`, để lệnh gõ tay dùng cùng thiết lập với dịch vụ (đọc `service.env` và biết thư mục khóa). Thêm dòng sau vào cuối `~/.bashrc` (hoặc `~/.zshrc` nếu dùng zsh), rồi mở một cửa sổ dòng lệnh mới:

    ```bash
    gdrive-rag() { ( set -a; . ~/.config/mcp-gdrive-rag/service.env; GDRAG_SECRETS_DIR=~/.config/mcp-gdrive-rag/secrets; exec ~/.mcp-gdrive-rag/.venv/bin/gdrive-rag "$@" ); }
    ```

    Kết quả: `gdrive-rag key list` chạy được ở bất kỳ thư mục nào. Vì vậy, trong `service.env`, nếu một dòng có nhiều link thì ngăn cách chúng bằng dấu phẩy, không dùng dấu cách.

11. Tạo khóa cho agent và kết nối agent theo [Kết nối với agent](#kết-nối-với-agent).

Với cách này, mọi lệnh `sudo docker compose exec gdrive-rag gdrive-rag` trong hướng dẫn đổi thành lệnh tắt `gdrive-rag` ở bước 10. Các lệnh riêng của cách này:

| Việc | Lệnh |
| --- | --- |
| Xem trạng thái | `systemctl --user status mcp-gdrive-rag` |
| Xem nhật ký | `journalctl --user -u mcp-gdrive-rag -n 100` |
| Khởi động lại (sau khi sửa `service.env`) | `systemctl --user restart mcp-gdrive-rag` |
| Cập nhật mã mới | Chép mã mới vào `~/mcp-gdrive-rag`, chạy `~/.mcp-gdrive-rag/.venv/bin/pip install ~/mcp-gdrive-rag`, chép lại tệp dịch vụ như bước 9 (dòng `cp` rồi `systemctl --user daemon-reload`), rồi khởi động lại |
| Dừng hẳn | `systemctl --user disable --now mcp-gdrive-rag` |
| Sao lưu | Chép thư mục `~/.local/share/mcp-gdrive-rag` khi dịch vụ đã dừng; giữ thêm một bản `~/.config/mcp-gdrive-rag` (cả thư mục `secrets`) ở nơi kín. Không cần sao lưu `~/.cache/mcp-gdrive-rag` |

## Kết nối với agent

Dịch vụ là một máy chủ MCP chuẩn. MCP là cách chung để một agent nói chuyện với công cụ bên ngoài. Địa chỉ của dịch vụ là:

```text
http://127.0.0.1:8765/mcp
```

Mỗi agent cần một khóa truy cập (API key) riêng do chính dịch vụ cấp. Agent gửi khóa đó kèm mỗi lần gọi; không có khóa, hoặc khóa sai hay đã bị thu hồi, thì dịch vụ trả lỗi `401` và không cho đọc gì. Riêng địa chỉ kiểm tra sức khỏe `/healthz` không cần khóa.

### Bước 1: tạo khóa cho agent

Chạy trên VPS, trong `~/mcp-gdrive-rag`. Mỗi agent một khóa, đặt tên theo agent (chữ thường, số và dấu `-`, tối đa 40 ký tự):

```bash
sudo docker compose exec gdrive-rag gdrive-rag key create --name claude-code
```

Kết quả: màn hình in một dòng bắt đầu bằng `gdr_`, đó là khóa. Ngay dưới là dòng `Store this key now: it is shown only once`: khóa chỉ hiện một lần duy nhất, dịch vụ chỉ giữ bản băm (hash) của nó nên không thể xem lại. Chép khóa vào bước 2 ngay. Mất khóa thì thu hồi và tạo khóa mới.

Khóa mới dùng được ngay, không cần khởi động lại dịch vụ. Các lệnh khác:

| Việc | Lệnh |
| --- | --- |
| Xem các khóa đang dùng (không bao giờ hiện khóa) | `sudo docker compose exec gdrive-rag gdrive-rag key list` |
| Xem cả khóa đã thu hồi | `sudo docker compose exec gdrive-rag gdrive-rag key list --all` |
| Thu hồi một khóa | `sudo docker compose exec gdrive-rag gdrive-rag key revoke <tên hoặc mã gdr_xxxxxxxx>` |

Khóa là bí mật như mật khẩu. Khóa đã lỡ dán vào cuộc trò chuyện với agent, vào nhật ký, vào tin nhắn hay vào tệp được đưa lên GitHub thì coi như đã lộ: thu hồi ngay bằng `key revoke` rồi tạo khóa mới.

Nếu chạy thẳng trên VPS không qua Docker, gõ `gdrive-rag key create --name claude-code` (lệnh tắt ở bước 10 của [Cách chạy thứ hai](#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker)).

### Bước 2: đưa khóa cho agent

Dịch vụ chỉ nhận kết nối từ chính VPS (`127.0.0.1`). Chọn một trong hai cách:

- Cách A (ít bước nhất): chạy agent ngay trên VPS (qua SSH). Dùng địa chỉ `http://127.0.0.1:8765/mcp` như đã ghi.
- Cách B: agent chạy trên máy khác (laptop của bạn, hoặc Antigravity cài trên máy bạn). Trên máy đó, mở một cửa sổ dòng lệnh, chạy lệnh dưới đây và để cửa sổ mở:

  ```bash
  ssh -N -L 8765:127.0.0.1:8765 <tài-khoản>@<địa-chỉ-vps>
  ```

  Lệnh này gọi là đường hầm SSH: cổng 8765 trên máy bạn được nối an toàn tới cổng 8765 trên VPS. Agent trên máy bạn vẫn dùng địa chỉ `http://127.0.0.1:8765/mcp`. Đóng cửa sổ là mất kết nối.

Mở cho máy khác dùng qua tên miền và HTTPS (ví dụ Cloudflare Tunnel) là việc cấu hình riêng của VPS, nằm ngoài dịch vụ này. Khi đó, thêm đúng tên miền mà đường hầm gửi tới vào `.env`, ví dụ `GDRAG_ALLOWED_HOSTS=mcp.<tên-miền-của-bạn>` (không có cổng; nhiều tên thì ngăn cách bằng dấu phẩy), rồi chạy `sudo docker compose up -d`. Agent vẫn phải gửi khóa như dưới đây. Không mở thẳng cổng 8765 ra Internet ([Bảo mật](#bảo-mật)).

Chọn agent bạn dùng. Trong các lệnh dưới, thay `<khóa>` bằng khóa `gdr_...` vừa tạo.

#### Claude Code

Chạy lệnh này trên VPS, bằng tài khoản bạn dùng Claude Code:

```bash
claude mcp add --transport http --scope user mcp-gdrive-rag http://127.0.0.1:8765/mcp --header "Authorization: Bearer <khóa>"
```

`--scope user` cho Claude Code dùng dịch vụ ở mọi thư mục dự án; bỏ phần này nếu chỉ muốn dùng trong thư mục hiện tại. Claude Code lưu khóa trong tệp `~/.claude.json` của bạn; đừng đưa tệp đó lên GitHub. Lệnh này nằm lại trong lịch sử lệnh của shell; muốn xóa, chạy `history -c` sau đó.

Cách kiểm tra: chạy `claude mcp get mcp-gdrive-rag`, dòng `Authorization` hiện `[REDACTED]` (khóa được giấu). Chạy `claude mcp list`: dòng `mcp-gdrive-rag` hiện trạng thái đã kết nối (`Connected`). Trong Claude Code, gõ `/mcp` cũng cho thấy danh sách này.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

#### Codex (OpenAI)

Codex không ghi khóa vào cấu hình mà đọc nó từ một biến môi trường. Làm trên VPS, bằng tài khoản bạn dùng Codex (dòng lệnh `codex`, hoặc phần mở rộng cho trình soạn thảo; hai bản này dùng chung cấu hình).

1. Tạo một tệp chỉ bạn đọc được để giữ khóa, đặt cạnh cấu hình của Codex trong `~/.codex`. Lệnh `read -rs` hỏi khóa mà không hiện ra màn hình và không lưu vào lịch sử lệnh; dán khóa rồi nhấn Enter:

   ```bash
   mkdir -p ~/.codex
   read -rs GDR_KEY && printf 'export MCP_GDRIVE_RAG_API_KEY=%s\n' "$GDR_KEY" > ~/.codex/mcp-gdrive-rag.env && unset GDR_KEY
   chmod 600 ~/.codex/mcp-gdrive-rag.env
   ```

2. Cho shell tự nạp tệp đó mỗi lần mở. Thêm dòng sau vào cuối `~/.bashrc` (hoặc `~/.zshrc` nếu dùng zsh):

   ```bash
   [ -f ~/.codex/mcp-gdrive-rag.env ] && . ~/.codex/mcp-gdrive-rag.env
   ```

3. Đăng ký dịch vụ với Codex bằng lệnh sau:

   ```bash
   codex mcp add mcp-gdrive-rag --url http://127.0.0.1:8765/mcp --bearer-token-env-var MCP_GDRIVE_RAG_API_KEY
   ```

   Cách khác cho cùng kết quả: thêm đoạn này vào `~/.codex/config.toml` (tạo tệp nếu chưa có):

   ```toml
   [mcp_servers.mcp-gdrive-rag]
   url = "http://127.0.0.1:8765/mcp"
   bearer_token_env_var = "MCP_GDRIVE_RAG_API_KEY"
   ```

4. Mở một cửa sổ dòng lệnh mới (để shell nạp khóa), rồi mới chạy `codex`. Nếu Codex đang mở, hãy thoát rồi mở lại từ cửa sổ mới.

Cách kiểm tra: chạy `codex mcp list`, dòng `mcp-gdrive-rag` phải có trong danh sách. Trong màn hình `codex`, gõ `/mcp` để xem các máy chủ đang hoạt động.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

Codex mở từ ứng dụng trên màn hình (biểu tượng, menu) không đọc `~/.bashrc`, nên không có khóa và dịch vụ trả `401`. Hãy mở Codex từ cửa sổ dòng lệnh, hoặc đặt biến `MCP_GDRIVE_RAG_API_KEY` theo cách ứng dụng đó hướng dẫn. Bản Codex quá cũ không hiểu `url` hay `bearer_token_env_var` thì hãy cập nhật Codex.

#### Antigravity (Google)

Antigravity đọc cấu hình MCP từ tệp `mcp_config.json`. Theo tài liệu của Antigravity tại thời điểm viết, máy chủ từ xa kiểu này được khai báo bằng khóa `serverUrl` (đúng chữ hoa chữ thường), và khóa truy cập nằm trong mục `headers`. Antigravity thường được cài trên máy của bạn, không phải trên VPS; khi đó hãy mở đường hầm SSH ở cách B trước. Bản dòng lệnh (Antigravity CLI) chạy được ngay trên VPS (cách A).

1. Mở tệp cấu hình:
   - Antigravity IDE: bấm dấu `…` ở đầu khung agent bên cạnh, chọn **MCP Servers**, rồi **Manage MCP Servers**, rồi **View raw config**.
   - Antigravity App: bấm **Customizations** ở thanh bên, chọn **Installed**, tìm mục **MCP Servers**, bấm **Copy Config File Path** để lấy đường dẫn tệp, rồi mở tệp đó.
   - Antigravity CLI: sửa tệp `~/.gemini/config/mcp_config.json` (dùng cho mọi dự án), hoặc `.agents/mcp_config.json` trong thư mục dự án (chỉ dùng cho dự án đó).
2. Thêm đoạn sau. Nếu tệp đã có `mcpServers`, chỉ thêm mục `mcp-gdrive-rag` vào trong đó:

   ```json
   {
     "mcpServers": {
       "mcp-gdrive-rag": {
         "serverUrl": "http://127.0.0.1:8765/mcp",
         "headers": {
           "Authorization": "Bearer <khóa>"
         }
       }
     }
   }
   ```

3. Lưu tệp. Tệp này giờ chứa khóa: đừng đưa nó lên GitHub, và với tệp `.agents/mcp_config.json` trong dự án thì thêm nó vào `.gitignore`. Nếu Antigravity chưa nhận ra, bấm **Restart** ở mục máy chủ MCP (trong dấu `⋮` cạnh tên máy chủ), hoặc mở lại Antigravity.

Cách kiểm tra: trong Antigravity App, mục **MCP Servers** hiện `mcp-gdrive-rag` với chấm xanh và số công cụ. Trong Antigravity CLI, gõ `/mcp` và nhấn Enter để xem trạng thái. Lần đầu agent gọi một công cụ, Antigravity hỏi bạn cho phép; hãy đọc rồi đồng ý.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

Đường dẫn tệp có thể khác giữa các bản Antigravity (một số hướng dẫn khác ghi `~/.gemini/antigravity/mcp_config.json`); hãy dùng đường dẫn mà chính ứng dụng của bạn hiện ra. Tài liệu của Antigravity không nói rõ có chấp nhận địa chỉ `http://` trên máy mình hay không, nên phần này chưa được thử trên máy thật. Nếu Antigravity không kết nối được, chạy `curl http://127.0.0.1:8765/healthz` trên máy đó: phải thấy `{"ok":true}`. Nếu thấy lỗi, đường hầm SSH chưa mở.

#### Agent khác

Mọi agent hỗ trợ MCP kiểu Streamable HTTP đều dùng được: đưa cho nó địa chỉ `http://127.0.0.1:8765/mcp` và một header `Authorization` có giá trị `Bearer <khóa>`. Không bao giờ đặt khóa vào địa chỉ (ví dụ `...?key=...`): dịch vụ từ chối với lỗi `400`.

Nếu agent chỉ hỗ trợ MCP chạy qua lệnh (stdio), có thể dùng chương trình trung gian `mcp-remote` mà nhiều agent khuyên dùng: khai báo lệnh `npx mcp-remote http://127.0.0.1:8765/mcp --header "Authorization: Bearer <khóa>"` (cần Node.js trên máy đó). Cách này đã được thử với dịch vụ này: kết nối, xem danh sách công cụ và gọi công cụ đều chạy được.

### Khi agent không kết nối được

Thử nhanh trên VPS:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8765/mcp -H "Authorization: Bearer <khóa>"
```

Mã khác `401`, `421`, `429` nghĩa là khóa đã được nhận (thường là `400` hoặc `406`, vì lệnh thử không gửi nội dung MCP). Ý nghĩa và cách xử lý từng mã lỗi (`400`, `401`, `403`, `421`, `429`, `503`) nằm trong [docs/troubleshooting.md](docs/troubleshooting.md#agent-không-kết-nối-được).

## Bắt đầu nhanh

Sau khi cài và kết nối agent, kiểm tra dịch vụ đã đọc được tài liệu:

1. Xem tiến độ đọc tài liệu:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag status
   ```

   Kết quả: mục `documents` có `indexed` lớn hơn 0. Thư mục lớn cần vài phút đến vài giờ cho lần đầu.

   Trong lúc đang đọc, mục `sync` có thêm phần `progress` cho biết dịch vụ đang ở bước nào: `listing` (liệt kê tệp), `extracting` (đọc nội dung tệp) hay `embedding` (tính dữ liệu cho tìm theo ý nghĩa). `files_done` là số tệp đã xong trên tổng `files_total` của mỗi nguồn. Đọc xong thì `progress` trở về `null`.

2. Tùy chọn: xem các tệp bị bỏ qua. Mục `skipped` đếm các tệp dịch vụ chưa đọc được loại tệp đó, ví dụ tệp nén `.rar`, `.zip` hay lối tắt Drive. Các tệp này không lỗi, chỉ không được tìm. Lệnh sau liệt kê tối đa 100 tệp đầu:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag status --skipped
   ```

3. Mở agent của bạn và hỏi: "Dùng mcp-gdrive-rag tìm tài liệu về `<chủ đề của bạn>`".

   Kết quả: agent trả lời kèm tên tệp, vị trí (trang, trang chiếu hoặc trang tính) và link Drive.

## Cách dùng

Phần lớn thời gian bạn chỉ nói chuyện với agent; agent tự gọi các công cụ của dịch vụ. Danh sách công cụ và tham số nằm trong [docs/tools.md](docs/tools.md).

### Tìm trong một thư mục hoặc một tệp

Bạn có thể bảo agent chỉ tìm trong một thư mục (gồm cả các thư mục con bên trong) hoặc chỉ trong vài tệp, để kết quả gọn và đúng chỗ hơn. Hãy dán link Drive của thư mục hoặc tệp vào câu hỏi, hoặc gọi đúng tên thư mục. Ví dụ câu hỏi cho agent:

- "Dùng mcp-gdrive-rag tìm 'hạn thanh toán' chỉ trong thư mục https://drive.google.com/drive/folders/…"
- "Trong thư mục Kế toán, tìm các báo cáo thuế năm 2025." Agent sẽ tự xem cây thư mục để biết thư mục Kế toán ở đâu.
- "Chỉ tìm trong tệp https://docs.google.com/document/d/…/edit: điều khoản phạt hợp đồng là gì?"
- "Thư mục Hợp đồng có những thư mục con nào?"

Kết quả: agent chỉ trả lời bằng tài liệu nằm trong thư mục hoặc tệp đó. Nếu thư mục hoặc tệp chưa được đọc vào chỉ mục, agent báo rõ là không tìm thấy nó, thay vì trả về kết quả rỗng.

Khi tìm trong một nguồn, agent nên truyền cùng nguồn đó khi đọc nội dung tài liệu (tham số `source` của công cụ `read`). Tài liệu không nằm trong nguồn đó sẽ bị từ chối, kể cả khi nó vẫn còn trong chỉ mục nhờ nguồn khác.

Nguồn vừa thêm cần một lần đọc đầu tiên. Trong lúc đó bạn vẫn tìm được trong các tệp đã đọc xong, kèm một lời nhắc như `source 'Kế toán' is still on its first sync (120 of 433 files indexed)`, nghĩa là mới đọc 120 trên 433 tệp. Kết quả lúc này chưa đủ; hãy hỏi lại khi đọc xong.

Thư mục mới thêm hoặc mới đổi tên trên Drive được cập nhật ở lần đọc kế tiếp (tối đa 15 phút, hoặc ngay khi bạn nhờ agent đọc lại Drive). Đổi tên hay chuyển thư mục không làm dịch vụ đọc lại nội dung tệp.

Muốn tự thử trên VPS, chạy lệnh tìm kèm `--folder` (link thư mục) hoặc `--file` (link tệp, dùng nhiều lần được):

```bash
sudo docker compose exec gdrive-rag gdrive-rag search "báo cáo thuế" --folder "<link thư mục>"
```

### Thêm hoặc bớt nguồn ngay từ agent

Ba công cụ sau luôn có sẵn cho agent, không cần gõ lệnh và không cần bật `GDRAG_ADMIN_TOOLS`:

- `add_source`: thêm một link thư mục hoặc tệp Drive (hoặc `local:<đường dẫn>`) và bắt đầu đọc ngay.
- `remove_source`: bỏ một nguồn. Agent báo trước sẽ bỏ bao nhiêu tài liệu khỏi chỉ mục, và chỉ làm khi bạn đồng ý.
- `set_path_rules`: đặt quy tắc hạ thấp, ẩn hoặc loại tệp ([Hạ thấp, ẩn hoặc loại tệp khỏi chỉ mục](#hạ-thấp-ẩn-hoặc-loại-tệp-khỏi-chỉ-mục)). Cũng báo trước, và chỉ làm khi bạn đồng ý.

Ví dụ câu nói với agent:

- "Thêm thư mục Drive này làm nguồn: https://drive.google.com/drive/folders/…"
- "Bỏ nguồn Kế toán đi."

Kết quả: agent nói rõ đã thêm hay bỏ gì. Nguồn mới được đọc ngay, và lúc đầu chỉ tìm được trong các tệp đã đọc xong.

Chỉ nguồn Google xác nhận là bạn có quyền mở mới được lưu. Lệnh `source add` trên VPS cũng vậy: nếu Google chưa cho mở, nguồn không được lưu. Sau khi thêm bằng lệnh, dịch vụ đọc nguồn ở lần đọc kế tiếp, hoặc bạn chạy `sudo docker compose exec gdrive-rag gdrive-rag sync`. Khi Drive đang được đọc, việc bỏ nguồn bị từ chối; hãy thử lại khi `sync_status` báo đã xong.

Các công cụ đổi quyền Google hay khóa tìm theo ý nghĩa thì tắt sẵn ([Quản trị từ agent (tùy chọn)](#quản-trị-từ-agent-tùy-chọn)).

### Nguồn là thư mục trên VPS

Ngoài Drive, dịch vụ đọc được một thư mục nằm ngay trên VPS, ví dụ thư mục chứa hợp đồng bạn tải về. Dịch vụ chỉ đọc, không sửa hay xóa gì trong thư mục đó.

1. Chọn thư mục gốc. Mở tệp `.env` trong `~/mcp-gdrive-rag` và thêm dòng sau, thay bằng đường dẫn của bạn:

   ```text
   GDRAG_LOCAL_HOST_DIR=/home/<tài-khoản>/tai-lieu
   ```

   Để trống thì dịch vụ dùng thư mục `./local` nằm cạnh `compose.yaml`. Trong container, thư mục này hiện ra là `/local`, chỉ đọc. Đừng tự đặt `GDRAG_LOCAL_ROOT` trong `.env`.

2. Cho dịch vụ quyền đọc tệp. Tệp cần quyền 644 và thư mục cần quyền 755, để người dùng của container (số 10001) đọc được:

   ```bash
   sudo chmod -R a+rX /home/<tài-khoản>/tai-lieu
   ```

3. Chạy lại dịch vụ:

   ```bash
   sudo docker compose up -d
   ```

4. Thêm một thư mục con của nó làm nguồn. Cách 1, nói với agent: "Thêm nguồn local:hop-dong" (`hop-dong` là thư mục con trong thư mục gốc; `local:.` là cả thư mục gốc). Cách 2, dùng lệnh:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag source add local:hop-dong
   ```

   Kết quả: nguồn hiện trong `source list`, rồi được đọc ở lần đọc kế tiếp (tối đa 15 phút, hoặc chạy `gdrive-rag sync`).

Với cách chạy thứ hai, đặt `GDRAG_LOCAL_ROOT` trong `service.env` thay cho bước 1 và bỏ bước 3, rồi khởi động lại dịch vụ systemd.

Những điều nên biết:

- Tệp và thư mục có tên bắt đầu bằng dấu chấm (như `.git`) hoặc tệp khóa tạm của Word (`~$...`) bị bỏ qua.
- Đường dẫn ngoài thư mục gốc bị từ chối, giống như không có.
- Thư mục gốc không được là `/` hay chính thư mục nhà, và không được chứa hay nằm trong các thư mục riêng của dịch vụ (thư mục dữ liệu, thư mục `secrets`, thư mục bộ nhớ đệm; với cách chạy thứ hai còn có `~/.mcp-gdrive-rag`, `~/.config/mcp-gdrive-rag`, `~/.local/state/mcp-gdrive-rag`, `~/.local/state/log/mcp-gdrive-rag` và `~/.cache/mcp-gdrive-rag`). Nếu vi phạm, dịch vụ từ chối mọi nguồn `local:`, báo lỗi trong `sync_status` (mục `local_folder`) và không xóa gì khỏi chỉ mục; chọn một thư mục chỉ chứa tài liệu là xong. Với Docker, dịch vụ chỉ thấy `/local`, không thấy đường dẫn thật trên VPS, nên không tự kiểm tra được `GDRAG_LOCAL_HOST_DIR`: đừng đặt nó là `/`, thư mục nhà hay một thư mục chứa `~/mcp-gdrive-rag`.
- Thư mục dữ liệu và thư mục `secrets` không bao giờ bị đọc, kể cả khi chúng được gắn thêm vào trong thư mục gốc dưới một tên khác. Tệp trông giống khóa bí mật (khóa riêng, tệp khóa Google, mã đăng nhập) cũng bị từ chối và hiện là tệp lỗi.
- Tên tiếng Việt có dấu được nhận đúng, kể cả tên tệp chép từ máy Mac.
- Thư mục gốc trống, chưa gắn (ví dụ ổ đĩa chưa cắm) hoặc không đọc được: dịch vụ báo lỗi trong `sync_status` (mục `local_folder`) và không xóa gì khỏi chỉ mục. Cắm lại ổ đĩa là xong. Điều này cũng đúng với một thư mục nguồn bên trong, ví dụ ổ USB: nếu nó bỗng trống trong khi đã có tài liệu, dịch vụ không xóa gì.
- Nếu chính thư mục nguồn bị xóa trong khi thư mục gốc vẫn bình thường, nguồn đó được dọn khỏi chỉ mục.
- Drive hỏng hay thiếu quyền Google không ảnh hưởng nguồn trên VPS, và ngược lại.
- Đổi tên một tệp thì tệp được đọc lại, nhưng không phải tính lại dữ liệu ý nghĩa (bản scan thì nhận dạng chữ lại).
- Gỡ nguồn: nói "Bỏ nguồn local:hop-dong", agent báo trước rồi hỏi bạn đồng ý (`remove_source`).

### Hạ thấp, ẩn hoặc loại tệp khỏi chỉ mục

Đôi khi một thư mục chứa bản cũ hay bản gốc đính kèm (ví dụ thư mục `attachments`) và các bản này cứ đứng trên bài viết chính trong kết quả tìm. Bạn có thể đặt quy tắc cho từng nguồn, bằng lệnh hoặc bằng cách nhờ agent (công cụ `set_path_rules`). Có ba loại:

- `demote` (hạ thấp): tệp khớp vẫn được tìm, nhưng mọi kết quả của tệp đó xếp sau 10 tệp khác đứng ngay dưới nó, nên bài viết chính lên trước.
- `exclude` (ẩn): tệp khớp không hiện trong kết quả tìm. Tệp vẫn nằm trong chỉ mục; agent vẫn đọc được tệp đó khi bạn đưa link, hoặc khi bạn bảo chỉ tìm trong đúng tệp đó.
- `ignore` (loại khỏi chỉ mục): dịch vụ không đọc thư mục hoặc tệp đó nữa. Khác với `exclude`, tệp bị xóa khỏi chỉ mục, agent không đọc được nữa, và dịch vụ không tải về hay xử lý nó. Dùng khi bạn không muốn dịch vụ chạm vào thư mục đó, ví dụ thư mục chứa ảnh nặng hoặc dữ liệu riêng tư.

Chọn thế nào: muốn tệp vẫn tìm được nhưng xuống thấp, dùng `demote`. Muốn tệp biến mất khỏi kết quả nhưng vẫn mở được khi có link, dùng `exclude`. Muốn dịch vụ bỏ hẳn, dùng `ignore`.

Quy tắc là mẫu đường dẫn, so với cột `path` trong kết quả tìm, không phân biệt chữ hoa và dấu tiếng Việt:

- `*` thay cho một phần tên, `**` thay cho nhiều tầng thư mục.
- `attachments/**` khớp mọi tệp trong mọi thư mục tên `attachments`, ở tầng nào cũng được.
- `*.bak` khớp mọi tệp có đuôi `.bak`.
- Mẫu bắt đầu bằng `/` chỉ khớp từ thư mục gốc của nguồn.
- Mỗi nguồn có tối đa 20 mẫu cho mỗi loại, mỗi mẫu tối đa 100 ký tự.
- Mẫu khớp mọi tệp (như `*` hay `**/*`) bị từ chối. Mẫu ẩn làm mất hết mọi tệp của nguồn cũng bị từ chối; khi đó hãy bỏ nguồn bằng `source remove`.
- Một tệp nằm trong hai nguồn lồng nhau (một thư mục và thư mục con của nó, cùng được thêm làm nguồn) chỉ có một đường dẫn, tính từ nguồn đã liệt kê nó trước. Vì vậy mẫu bắt đầu bằng `/` của nguồn kia có thể không khớp, và mẫu ẩn của một nguồn cũng ẩn tệp đó khi tìm trong nguồn kia.

Để đặt quy tắc hạ thấp hoặc ẩn bằng lệnh:

1. Xem quy tắc hiện có và mẫu mới sẽ khớp bao nhiêu tệp (lệnh này chưa đổi gì):

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag source rules <số thứ tự hoặc tên nguồn>
   ```

2. Đặt quy tắc, ví dụ hạ thấp mọi tệp trong thư mục `attachments`:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag source rules 1 --demote "attachments/**"
   ```

   Kết quả: câu trả lời có `"applied": true` và số tệp mỗi mẫu khớp. Lần tìm kế tiếp đã dùng quy tắc mới.

#### Loại thư mục hoặc tệp khỏi chỉ mục (`ignore`)

Bạn nói với agent, ví dụ "Đừng đọc thư mục https://drive.google.com/drive/folders/… nữa". Agent trước hết cho xem sẽ loại bao nhiêu tài liệu và thư mục, rồi chỉ làm khi bạn đồng ý. Hoặc dùng lệnh, đưa link thư mục (hoặc tệp) hay mẫu đường dẫn:

```bash
sudo docker compose exec gdrive-rag gdrive-rag source rules <nguồn> --ignore "<link thư mục>"
```

Một mã Drive viết trơn chỉ được hiểu là mã khi dịch vụ đã biết nó; nếu chưa, hãy dán link hoặc viết `id:<mã>`. Mục nào chưa khớp gì, dịch vụ cảnh báo để bạn kiểm tra lỗi gõ. Với thư mục trên VPS, dùng `local:<đường dẫn>`, ví dụ `local:hop-dong/cu`.

Kết quả:

- Thư mục biến mất khỏi kết quả tìm và khỏi danh sách thư mục ngay. Ở lần đọc kế tiếp, nó được xóa hẳn khỏi chỉ mục. Nếu nhờ agent, lần đọc đó được xếp lịch ngay; nếu dùng lệnh, đó là lần đọc theo lịch 15 phút, hoặc bạn chạy `gdrive-rag sync`.
- Drive và thư mục trên VPS không bị đổi gì.
- Đổi tên hoặc chuyển thư mục đó trên Drive thì quy tắc vẫn đúng, vì nó nhớ thư mục theo mã chứ không theo tên.
- Các tệp bị loại hiện trong danh sách tệp bị bỏ qua (`status --skipped`) với lý do `ignored by rule`.
- Một tệp nằm trong hai nguồn mà một nguồn loại nó thì cả hai nguồn đều bỏ nó.
- Dịch vụ từ chối quy tắc làm trống cả nguồn; khi đó hãy bỏ nguồn.
- Muốn đọc lại: bỏ mục đó khỏi danh sách `--ignore`. Lần đọc kế tiếp đưa tệp trở lại.

Mỗi lần ghi `--demote`, `--exclude` hay `--ignore` là thay cả danh sách đó. Ghi `--demote` mà không kèm mẫu nào là xóa hết quy tắc hạ thấp. Đổi `demote` hay `exclude` không làm dịch vụ đọc lại tệp nào; đổi `ignore` thì có một lần đọc lại đầy đủ để áp dụng. `source list` cho thấy quy tắc của mỗi nguồn, và lệnh tìm kèm `--explain` cho thấy kết quả nào bị hạ thấp bởi mẫu nào.

### Việc thường ngày

Chạy các lệnh sau trong `~/mcp-gdrive-rag`. Với cách chạy thứ hai, đổi `sudo docker compose exec gdrive-rag gdrive-rag` thành lệnh tắt `gdrive-rag`.

| Việc | Lệnh |
| --- | --- |
| Thêm thư mục Drive | `sudo docker compose exec gdrive-rag gdrive-rag source add <link>` |
| Xem danh sách nguồn | `sudo docker compose exec gdrive-rag gdrive-rag source list` |
| Bỏ một nguồn | `sudo docker compose exec gdrive-rag gdrive-rag source remove <số thứ tự hoặc tên>` |
| Thêm thư mục trên VPS | `sudo docker compose exec gdrive-rag gdrive-rag source add local:<đường dẫn>` |
| Hạ thấp, ẩn hoặc loại tệp | `sudo docker compose exec gdrive-rag gdrive-rag source rules <nguồn> --demote "<mẫu>"` (hoặc `--exclude`, `--ignore`) |
| Xem trạng thái | `sudo docker compose exec gdrive-rag gdrive-rag status` |
| Xem tệp bị bỏ qua | `sudo docker compose exec gdrive-rag gdrive-rag status --skipped` |
| Đọc lại Drive ngay | `sudo docker compose exec gdrive-rag gdrive-rag sync` |
| Thử tìm một câu | `sudo docker compose exec gdrive-rag gdrive-rag search "<câu tìm>"` |
| Xem vì sao một kết quả đứng đầu | Thêm `--explain` vào cuối lệnh tìm ở dòng trước |
| Đọc một tài liệu | `sudo docker compose exec gdrive-rag gdrive-rag read <document_id hoặc link tệp>` |
| Đăng nhập Gmail lại | `sudo docker compose exec gdrive-rag gdrive-rag auth google` |
| Thêm hoặc đổi khóa OpenRouter | Ghi khóa mới vào tệp `secrets/embedding-api-key` như bước 4 của [Cài bằng Docker](#cài-bằng-docker), rồi `sudo docker compose restart gdrive-rag`. Với cách chạy thứ hai, tệp nằm ở `~/.config/mcp-gdrive-rag/secrets/embedding-api-key` (quyền 600), rồi `systemctl --user restart mcp-gdrive-rag` |
| Tắt tìm theo ý nghĩa | `sudo docker compose exec gdrive-rag gdrive-rag embedding remove --yes` |
| Xóa quyền Google đã lưu | `sudo docker compose exec gdrive-rag gdrive-rag auth remove --yes` |
| Tạo khóa cho một agent | `sudo docker compose exec gdrive-rag gdrive-rag key create --name <tên agent>` (khóa chỉ hiện một lần) |
| Xem các khóa | `sudo docker compose exec gdrive-rag gdrive-rag key list` |
| Thu hồi một khóa | `sudo docker compose exec gdrive-rag gdrive-rag key revoke <tên hoặc mã gdr_xxxxxxxx>` |
| Xem nhật ký | `sudo docker compose logs --tail 100 gdrive-rag` (trình ghi `local` của Docker giữ tối đa 100 MB, phần cũ hơn tự bị xóa) |
| Cập nhật mã mới | Theo [Cập nhật lên bản mới](#cập-nhật-lên-bản-mới) |

Dữ liệu chỉ mục, thiết lập và khóa của agent nằm trong ổ Docker tên `mcp-gdrive-rag-data`, nên vẫn còn khi bạn dựng lại container. Đây là thứ cần sao lưu (cùng tệp `.env` và thư mục `secrets`); với cách chạy thứ hai, sao lưu thư mục `~/.local/share/mcp-gdrive-rag` và `~/.config/mcp-gdrive-rag`. Thư mục bộ nhớ đệm (`/cache` trong container, `~/.cache/mcp-gdrive-rag` với cách chạy thứ hai) không cần sao lưu.

### Đọc bản scan bằng ngôn ngữ khác

Mặc định dịch vụ đọc chữ trong bản scan bằng tiếng Việt và tiếng Anh. Để thêm một ngôn ngữ, ví dụ tiếng Pháp (mã `fra`):

1. Mở tệp `Dockerfile`, tìm dòng `tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng` và thêm `tesseract-ocr-fra` vào cuối dòng đó.
2. Thêm dòng sau vào tệp `.env` (tạo tệp từ `.env.example` nếu chưa có):

   ```text
   GDRAG_OCR_LANGS=vie+eng+fra
   ```

3. Dựng lại dịch vụ:

   ```bash
   sudo docker compose up -d --build
   ```

   Kết quả: các bản scan mới hoặc vừa sửa được đọc bằng cả ba ngôn ngữ. Mã của mỗi ngôn ngữ là phần cuối tên gói, ví dụ `tesseract-ocr-jpn` là `jpn`.

Thêm nhiều ngôn ngữ làm việc đọc bản scan chậm hơn và đôi khi nhầm chữ hơn. Chỉ thêm ngôn ngữ mà tài liệu của bạn thật sự dùng. Với cách chạy thứ hai, cài gói `tesseract-ocr-<mã>` bằng `apt-get`, đặt `GDRAG_OCR_LANGS` trong `service.env`, rồi khởi động lại dịch vụ systemd.

### Cập nhật lên bản mới

Với Docker, chép mã mới lên VPS vào `~/mcp-gdrive-rag` (giữ nguyên tệp `.env` và các thư mục `secrets`, `local`), rồi chạy:

```bash
cd ~/mcp-gdrive-rag
sudo docker compose up -d --build
```

Kết quả: dòng cuối báo container `mcp-gdrive-rag-gdrive-rag-1` đã **Started**, và `status` cho thấy số tài liệu như trước. Cập nhật lên bản mới không làm dịch vụ đọc lại tệp hay tính lại dữ liệu ý nghĩa. Riêng các bản scan đã đọc bằng bộ nhận dạng chữ cũ (trước Tesseract) được đọc lại một lần ở lần đọc kế tiếp; các tệp khác không bị đọc lại. Những gì mỗi bản thay đổi nằm trong [CHANGELOG.md](CHANGELOG.md).

Với cách chạy thứ hai, xem dòng "Cập nhật mã mới" trong bảng của [Cách chạy thứ hai](#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker).

Từ bản 0.7.1 trở xuống lên 0.8.0: khóa bí mật chỉ còn đọc từ tệp. Trước khi chạy lệnh cập nhật:

1. Nếu `.env` (hoặc `service.env`) có dòng `GDRAG_EMBEDDING_API_KEY`, ghi khóa đó vào tệp `secrets/embedding-api-key` rồi xóa dòng.
2. Nếu `.env` có dòng `GDRAG_GOOGLE_CREDENTIALS`, đổi tên tệp nó trỏ tới thành `secrets/google-credentials` rồi xóa dòng. Với cách chạy thứ hai, thư mục là `~/.config/mcp-gdrive-rag/secrets`.
3. Tạo tệp còn thiếu trong hai tệp (để trống cũng được) và giao chúng cho dịch vụ như bước 4 của [Cài bằng Docker](#cài-bằng-docker) (bước 6 với cách chạy thứ hai).
4. Với cách chạy thứ hai, chép lại tệp dịch vụ systemd: `cp ~/mcp-gdrive-rag/deploy/mcp-gdrive-rag.service ~/.mcp-gdrive-rag/` rồi `systemctl --user daemon-reload`.

Ổ dữ liệu `mcp-gdrive-rag-data` và thư mục `~/.local/share/mcp-gdrive-rag` giữ nguyên, nên chỉ mục, khóa của agent và đăng nhập Gmail vẫn còn. Nếu quên bước 1 hay 2, dịch vụ vẫn chạy nhưng nhật ký báo dòng đó không còn được đọc.

## Cấu hình

Thiết lập lưu trong dịch vụ do lệnh `setup`, các lệnh quản trị và công cụ quản trị ghi. Giá trị ghi trong `.env` (hoặc `service.env` với cách chạy thứ hai) luôn thắng: nếu `.env` đã ghi một giá trị khác, lệnh và công cụ từ chối và nói tên dòng cần xóa. `sync_status` (và lệnh `status`, mục `settings_from`) cho biết mỗi mục lấy từ `.env` ("environment"), từ công cụ hoặc lệnh ("stored") hay mặc định ("default"). Sau khi sửa `.env`, chạy `sudo docker compose up -d`.

Các thiết lập hay đổi nhất:

- `GDRAG_SYNC_INTERVAL_MINUTES`: bao lâu kiểm tra nguồn một lần, mặc định 15 phút.
- `GDRAG_OCR_LANGS`: ngôn ngữ đọc bản scan, mặc định `vie+eng`.
- `GDRAG_LOCAL_HOST_DIR`: thư mục trên VPS cho nguồn `local:`, mặc định `./local`.
- `GDRAG_MEMORY_LIMIT`: trần bộ nhớ của container, mặc định `8g`.
- `GDRAG_ALLOWED_HOSTS`: tên miền mà đường hầm hay proxy gửi tới, mặc định trống.

Nếu `.env` đang ghi sẵn địa chỉ hay model tìm theo ý nghĩa, chạy một lần `sudo docker compose exec gdrive-rag gdrive-rag config import-env`. Lệnh này lưu các giá trị đó vào dịch vụ (không in khóa ra) và liệt kê những dòng trong `.env` có thể để trống. Để trống các dòng đó rồi chạy `sudo docker compose up -d`; từ đó bạn quản lý các mục này bằng lệnh hoặc bằng agent.

Mọi biến `GDRAG_*`, giá trị mặc định và nơi dữ liệu được lưu nằm trong [docs/configuration.md](docs/configuration.md).

### Quản trị từ agent (tùy chọn)

Thêm hoặc bớt nguồn và đặt quy tắc tệp thì agent làm được sẵn. Nếu muốn nhờ agent đổi quyền Google hay đổi khóa tìm theo ý nghĩa mà không phải gõ lệnh, bạn có thể bật thêm 7 công cụ quản trị. Khi đã bật, mọi agent có khóa truy cập đều gọi được các công cụ này, và một tài liệu trong Drive có thể chứa dòng chữ giả làm lời dặn cho agent ([Bảo mật](#bảo-mật)). Chỉ bật khi cần, chỉ cấp khóa cho agent bạn tin, và tắt lại khi xong việc.

1. Mở tệp `.env` trong `~/mcp-gdrive-rag` và thêm dòng:

   ```text
   GDRAG_ADMIN_TOOLS=1
   ```

2. Dựng lại dịch vụ:

   ```bash
   sudo docker compose up -d
   ```

   Kết quả: agent thấy thêm 7 công cụ quản trị. Muốn tắt, xóa dòng đó rồi chạy lại lệnh này.

Tệp khóa cho các công cụ này phải nằm trong thư mục khóa mà dịch vụ thấy (`/run/secrets` với Docker, chỉ có hai tệp `embedding-api-key` và `google-credentials`; `~/.config/mcp-gdrive-rag/secrets` với cách chạy thứ hai); agent chỉ cần tên tệp, nên khóa không phải dán vào cuộc trò chuyện. Khi tệp `embedding-api-key` có khóa, đổi khóa bằng cách sửa tệp đó rồi khởi động lại dịch vụ. Việc có thể làm mất dữ liệu luôn chạy hai lần: lần đầu agent chỉ kể sẽ xảy ra gì, lần sau mới làm khi bạn đồng ý; hãy đọc kỹ câu agent hỏi lại trước khi đồng ý. Danh sách 7 công cụ và các quy tắc của chúng (địa chỉ tìm theo ý nghĩa, khóa gắn với địa chỉ, thu hồi quyền Google) nằm trong [docs/tools.md](docs/tools.md#công-cụ-quản-trị).

## Bảo mật

- Dịch vụ chỉ nói HTTP thường, không mã hóa, và chỉ nghe trên `127.0.0.1:8765`. Không mở thẳng cổng 8765 ra Internet (bằng tường lửa của nhà cung cấp VPS hoặc sửa `compose.yaml`), vì khóa đi trên đường truyền có thể bị đọc trộm. Muốn dùng từ xa, dùng đường hầm SSH hoặc một đường hầm HTTPS do bạn tự dựng.
- Docker cũ hơn bản 28.0 có thể để máy khác cùng mạng nội bộ vào cổng `127.0.0.1`; hãy dùng Docker 28.0 trở lên.
- Ai có khóa `gdr_...` thì đọc được mọi tài liệu đã đọc vào chỉ mục, và thêm, bỏ nguồn hay đặt quy tắc. Cấp mỗi agent một khóa, và thu hồi khóa đã lộ bằng `key revoke`.
- `GDRAG_ADMIN_TOOLS=1` cho mọi agent có khóa đổi quyền Google và địa chỉ tìm theo ý nghĩa; mặc định tắt.
- Dịch vụ không cô lập gì. Với cách chạy thứ hai, nó chạy bằng tài khoản của bạn và đọc được mọi thứ tài khoản đó đọc được; việc kiểm tra thư mục gốc chỉ giới hạn những gì được đưa vào chỉ mục. Bản Docker chỉ thấy các thư mục được gắn vào container.
- Tệp quyền Google và khóa OpenRouter nằm trong thư mục `secrets`, không bao giờ trong `.env` hay biến môi trường; dịch vụ đọc chúng tại chỗ, không chép vào thư mục dữ liệu. Các khóa của agent (chỉ bản băm) và mã đăng nhập Gmail nằm trong thư mục dữ liệu. Mỗi tệp chỉ chủ của nó đọc được.

Cách báo một vấn đề bảo mật và chi tiết từng điểm nằm trong [SECURITY.md](SECURITY.md).

## Xử lý sự cố

- Nguồn báo `not found or not shared`: thư mục chưa chia sẻ cho email tài khoản dịch vụ, hoặc link sai. Chia sẻ thư mục với quyền Người xem, rồi chạy `sync`.
- Báo `Google sign-in expired`: đăng nhập Gmail hết hạn sau 7 ngày (ứng dụng ở chế độ Testing). Chạy `auth google`, hoặc chuyển sang tài khoản dịch vụ.
- Nhật ký báo `the google-credentials secret file cannot be read by this user`: tệp chưa giao cho dịch vụ. Chạy lại bước 4 của [Cài bằng Docker](#cài-bằng-docker).
- `docker compose up` báo `bind source path does not exist`: thiếu tệp `secrets/embedding-api-key` hoặc `secrets/google-credentials`. Tạo tệp (để trống cũng được) như bước 4.
- Nhật ký báo `GDRAG_EMBEDDING_API_KEY is no longer read`: bản này không đọc khóa từ `.env` nữa. Chuyển khóa vào tệp `secrets/embedding-api-key`, xóa dòng đó khỏi `.env`, rồi khởi động lại.
- Agent không thấy công cụ: dịch vụ chưa chạy, agent chưa đăng ký dịch vụ, hoặc agent chạy trên máy khác mà chưa mở đường hầm SSH. Chạy `sudo docker compose ps` và `curl http://127.0.0.1:8765/healthz` trên máy chạy agent, rồi làm lại [Kết nối với agent](#kết-nối-với-agent).
- Agent báo lỗi `401`: thiếu khóa, khóa sai hoặc đã thu hồi. Chạy `key list`, tạo khóa mới nếu cần và làm lại bước 2 của [Kết nối với agent](#kết-nối-với-agent).

Các trường hợp khác, gồm mọi mã lỗi HTTP, nằm trong [docs/troubleshooting.md](docs/troubleshooting.md).

## Tài liệu

| Tài liệu | Đọc khi bạn muốn |
| --- | --- |
| [docs/configuration.md](docs/configuration.md) | Tra mọi biến `GDRAG_*`, giá trị mặc định và nơi lưu dữ liệu |
| [docs/tools.md](docs/tools.md) | Tra mọi công cụ MCP mà agent gọi, kể cả 7 công cụ quản trị |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Sửa một lỗi theo hiện tượng hoặc mã lỗi HTTP |
| [SECURITY.md](SECURITY.md) | Biết dịch vụ bảo vệ gì, khóa nằm đâu và cách báo vấn đề bảo mật |
| [CHANGELOG.md](CHANGELOG.md) | Xem mỗi phiên bản thay đổi gì |

## Đóng góp

Kho này không nhận đóng góp từ bên ngoài. Chủ dự án và các agent lập trình thay đổi mã theo [CLAUDE.md](CLAUDE.md), gồm bốn lệnh kiểm tra phải đạt trước khi xong một thay đổi.

## Giấy phép

Apache License 2.0; xem [LICENSE](LICENSE). Một số phần mã lấy hoặc chỉnh từ dự án local-rag-mcp, liệt kê trong [NOTICE](NOTICE).
