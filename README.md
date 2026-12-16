# Cách cài mcp-gdrive-rag trên VPS

mcp-gdrive-rag giúp trợ lý AI (gọi tắt là agent) như Claude Code, Codex hay Antigravity tìm và đọc tài liệu trong Google Drive của bạn. Sau khi cài, bạn chỉ cần hỏi agent, ví dụ "tìm hợp đồng thuê văn phòng năm 2025", và agent trả lời kèm tên tệp, số trang và đường link Drive.

Dịch vụ chạy trong một Docker container trên chính VPS (hoặc chạy thẳng trên VPS, không cần Docker), chỉ nhận kết nối từ VPS đó (địa chỉ `127.0.0.1`), không mở ra Internet, và chỉ trả lời agent có khóa truy cập do chính dịch vụ cấp. Về kỹ thuật, đây là một máy chủ MCP chuẩn, nên agent nào biết MCP cũng dùng được.

> **Lưu ý:** Với Docker cũ hơn bản 28.0, cổng mở trên `127.0.0.1` vẫn có thể bị máy khác cùng mạng nội bộ truy cập; hãy dùng Docker 28.0 trở lên.

## Mục lục

- Dịch vụ làm gì
- Chuẩn bị
- Tạo quyền đọc Google Drive
- Các bước cài đặt
- Cách chạy thứ hai: chạy thẳng trên VPS, không dùng Docker
- Kết nối với agent
- Kiểm tra kết quả
- Tìm trong một thư mục hoặc một tệp
- Thêm hoặc bớt nguồn ngay từ agent
- Nguồn là thư mục trên VPS
- Hạ thấp, ẩn hoặc loại tệp khỏi chỉ mục
- Việc thường ngày
- Cập nhật từ bản cài cũ tên google-drive-rag
- Quản trị từ agent (tùy chọn)
- Xử lý sự cố

## Dịch vụ làm gì

- Đọc các thư mục, tệp hoặc bộ nhớ dùng chung (shared drive) mà bạn đưa link. Cũng đọc được thư mục nằm ngay trên VPS (phần "Nguồn là thư mục trên VPS").
- Hiểu Google Docs, Sheets, Slides, Word, Excel, PowerPoint (cả bản cũ `.doc`, `.xls`, `.ppt`), PDF (cả bản scan, nhờ nhận dạng chữ trong ảnh, gọi là OCR), ảnh chụp tài liệu (`.jpg`, `.png`, `.webp`), RTF, Markdown, văn bản, JSON, CSV và trang HTML.
- Đọc được chữ tiếng Việt có dấu và tiếng Anh trong bản scan và ảnh chụp. Cách thêm ngôn ngữ khác ở phần "Việc thường ngày".
- Cứ 15 phút kiểm tra Drive một lần: tệp mới được thêm, tệp sửa được đọc lại, tệp bị xóa hoặc thôi chia sẻ thì bị bỏ khỏi chỉ mục. Chỉ mục (index) là bản sao đã sắp xếp để tìm nhanh, nằm trên VPS.
- Không muốn chờ 15 phút? Nói với agent, ví dụ "Tôi vừa thêm tệp vào Drive, đọc lại Drive giúp tôi". Agent sẽ bảo dịch vụ đọc Drive ngay, rồi xem tiến độ. Mỗi phút chỉ nhận một yêu cầu như vậy, và lịch 15 phút vẫn chạy như cũ.
- Chỉ đọc. Dịch vụ không bao giờ sửa hay xóa gì trên Drive.

## Chuẩn bị

Khi cài, dịch vụ chỉ hỏi bạn ba thứ:

1. **Khóa API cho tìm kiếm theo ý nghĩa** (không bắt buộc). Khóa API là một chuỗi bí mật để dịch vụ dùng tài khoản OpenRouter của bạn. Có khóa thì agent tìm được cả câu hỏi diễn đạt khác chữ trong tài liệu. Không có khóa thì vẫn tìm theo từ, và bạn có thể thêm khóa sau. Tạo khóa tại trang **Keys** của OpenRouter (`openrouter.ai/settings/keys`).
2. **Tệp quyền đọc Google Drive** (tệp JSON). Cách tạo ở phần sau.
3. **Link Google Drive** của các thư mục hoặc tệp cần tìm. Mở thư mục trên Drive và chép địa chỉ trên thanh trình duyệt.

Bạn cũng cần:

- Một VPS Linux, đăng nhập được bằng SSH (ví dụ `ssh ten-ban@dia-chi-vps`).
- Một agent đã cài trên VPS đó: Claude Code, Codex hoặc Antigravity (xem phần "Kết nối với agent"). Agent chạy trên máy khác cũng dùng được, nhưng cần thêm một bước nối (đường hầm SSH).
- Thư mục mã nguồn `mcp-gdrive-rag` trên máy của bạn. Nếu thư mục tải về có tên khác, hãy đổi tên nó thành `mcp-gdrive-rag` để khớp với các lệnh trong hướng dẫn này.

## Tạo quyền đọc Google Drive

Có hai cách. Trên VPS nên dùng cách 1, vì nó không hết hạn và không cần đăng nhập lại.

### Cách 1: tài khoản dịch vụ (khuyên dùng)

Tài khoản dịch vụ (service account) là một "người dùng máy" có địa chỉ email riêng. Bạn chia sẻ thư mục cho email đó giống như chia sẻ cho đồng nghiệp.

1. Mở `console.cloud.google.com`, đăng nhập bằng Gmail của bạn và tạo một dự án mới, ví dụ tên `drive-rag`.
2. Vào **APIs & Services** > **Library**, tìm **Google Drive API** và nhấn **Enable**.
3. Vào **IAM & Admin** > **Service Accounts**, nhấn **Create service account**, đặt tên `drive-reader`, rồi nhấn **Done**. Không cần cấp vai trò nào.
4. Mở tài khoản vừa tạo, chọn thẻ **Keys** > **Add key** > **Create new key** > **JSON**.

   Kết quả: trình duyệt tải về một tệp `.json`. Đây là chìa khóa bí mật, đừng gửi cho ai.

5. Chép địa chỉ email của tài khoản dịch vụ (dạng `drive-reader@drive-rag-123.iam.gserviceaccount.com`).
6. Trên Google Drive, chia sẻ từng thư mục cần tìm cho email đó với quyền **Người xem** (Viewer).

### Cách 2: đăng nhập Gmail (OAuth)

Dùng khi bạn không muốn chia sẻ thư mục cho tài khoản dịch vụ.

1. Trong cùng dự án Google Cloud, bật **Google Drive API** như bước 2 ở trên.
2. Vào **Google Auth Platform**, điền tên ứng dụng và email của bạn, chọn đối tượng **External**, rồi thêm Gmail của bạn vào danh sách **Test users**.
3. Vào **Clients** > **Create client**, chọn loại **Desktop app**, rồi tải tệp JSON về.

> **Quan trọng:** Khi ứng dụng còn ở trạng thái **Testing**, Google cho quyền đăng nhập hết hạn sau 7 ngày. Khi đó dịch vụ báo lỗi đăng nhập và bạn phải chạy lại lệnh `auth google` (xem phần "Việc thường ngày"). Muốn tránh, hãy dùng cách 1.

## Các bước cài đặt

Đây là cách chính: dịch vụ chạy trong Docker. Nếu không dùng Docker, xem phần "Cách chạy thứ hai" ngay sau phần này.

1. Chép thư mục mã nguồn lên VPS. Trên máy của bạn, chạy:

   ```bash
   scp -r mcp-gdrive-rag ten-ban@dia-chi-vps:~/
   ```

   Kết quả: trên VPS có thư mục `~/mcp-gdrive-rag`.

2. Đăng nhập VPS và cài Docker (bỏ qua nếu đã có):

   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   ```

   Kết quả: lệnh `docker --version` in ra số phiên bản.

3. Chép tệp JSON quyền Google lên VPS vào thư mục `secrets`. Trên máy của bạn, chạy (thay tên tệp cho đúng):

   ```bash
   ssh ten-ban@dia-chi-vps 'mkdir -p ~/mcp-gdrive-rag/secrets'
   scp ten-tep-da-tai.json ten-ban@dia-chi-vps:~/mcp-gdrive-rag/secrets/google.json
   ```

4. Trên VPS, giao tệp đó cho dịch vụ và khóa lại để người khác không đọc được:

   ```bash
   cd ~/mcp-gdrive-rag
   sudo chown -R 10001:10001 secrets && sudo chmod 600 secrets/google.json
   ```

5. Dựng và chạy dịch vụ. Lần đầu mất khoảng 5 đến 15 phút vì phải tải LibreOffice và bộ nhận dạng chữ:

   ```bash
   sudo docker compose up -d --build
   ```

   Kết quả: dòng cuối báo container `mcp-gdrive-rag-gdrive-rag-1` đã **Started**.

6. Trả lời ba câu hỏi cài đặt:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag setup
   ```

   - Câu 1: dán khóa OpenRouter, hoặc nhấn Enter để bỏ qua. Ký tự gõ vào không hiện ra, đó là bình thường.
   - Câu 2: gõ `1` nếu dùng tài khoản dịch vụ, `2` nếu dùng đăng nhập Gmail; đường dẫn tệp là `/secrets/google.json`.
   - Câu 3: dán từng link Drive, mỗi link một dòng, rồi nhấn Enter ở dòng trống để kết thúc.

   Nếu chọn `2`, màn hình hiện một địa chỉ dài. Mở địa chỉ đó trên máy tính của bạn, đăng nhập và nhấn **Allow**. Trình duyệt sẽ báo không mở được trang `localhost`, đó là bình thường. Chép toàn bộ địa chỉ trên thanh trình duyệt và dán vào VPS.

   Kết quả: màn hình liệt kê các nguồn đã thêm với tên thư mục Drive.

7. Bắt đầu đọc Drive ngay, không chờ 15 phút:

   ```bash
   sudo docker compose restart gdrive-rag
   ```

8. Tạo khóa truy cập cho agent và kết nối agent: xem phần "Kết nối với agent".

> **Lưu ý:** Không muốn trả lời câu hỏi? Chép `.env.example` thành `.env`, điền ba giá trị vào đó (đường dẫn tệp là `/secrets/google.json`), rồi chạy lại bước 5. Cách này chỉ đủ với tài khoản dịch vụ; đăng nhập Gmail vẫn cần bước 6 một lần.

## Cách chạy thứ hai: chạy thẳng trên VPS, không dùng Docker

Cách chính vẫn là Docker như phần trên. Cách này dành cho khi bạn không muốn hoặc không dùng được Docker: dịch vụ chạy như một chương trình bình thường của tài khoản bạn, do systemd tự bật khi VPS khởi động và tự chạy lại khi bị lỗi.

> **Cảnh báo:** Chỉ chạy một trong hai cách. Cả hai cùng dùng cổng `127.0.0.1:8765`, nên chạy cùng lúc thì cách bật sau báo lỗi cổng đã bị chiếm. Hai cách cũng **không dùng chung chỉ mục và khóa**: Docker giữ chỉ mục trong ổ Docker `google-drive-rag_gdrive-rag-data`, còn cách này giữ trong thư mục `~/.gdrive-rag`. Chuyển sang cách này nghĩa là dịch vụ đọc lại Drive từ đầu, và bạn phải tạo lại khóa cho agent. Trước khi chuyển, dừng Docker bằng `sudo docker compose down` (không thêm `-v`, để giữ chỉ mục cũ phòng khi quay lại).

1. Cài Python 3.12 (hoặc 3.13) và các chương trình đọc tệp mà bản Docker vẫn cài sẵn. Trên Ubuntu 24.04 hoặc Debian 13:

   ```bash
   sudo apt-get update
   sudo apt-get install -y --no-install-recommends python3.12-venv \
     libreoffice-writer-nogui libreoffice-calc-nogui libreoffice-impress-nogui \
     tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng fonts-dejavu-core
   ```

   Trên Debian 13, gói Python có tên `python3.13-venv`, và các lệnh dưới dùng `python3.13` thay cho `python3.12`.

2. Cài dịch vụ vào thư mục mã nguồn:

   ```bash
   cd ~/mcp-gdrive-rag
   python3.12 -m venv .venv
   .venv/bin/pip install .
   ```

3. Kiểm tra bộ nhận dạng chữ đọc được tiếng Việt:

   ```bash
   .venv/bin/python -m gdrive_rag.ocr
   ```

   Kết quả: màn hình in lại một dòng tiếng Việt có dấu đọc được từ ảnh thử. Nếu thấy `OCR self-test failed`, xem lại bước 1.

4. Trả lời ba câu hỏi cài đặt như bước 6 của phần trên. Đường dẫn tệp Google lúc này là đường dẫn thật trên VPS, ví dụ `/home/ten-ban/mcp-gdrive-rag/secrets/google.json`. Tệp đó phải thuộc tài khoản của bạn với quyền `600` (`chmod 600 secrets/google.json`; không cần `chown 10001` như bản Docker):

   ```bash
   .venv/bin/gdrive-rag --data-dir ~/.gdrive-rag setup
   ```

5. Tạo khóa cho agent (xem phần "Kết nối với agent"):

   ```bash
   .venv/bin/gdrive-rag --data-dir ~/.gdrive-rag key create --name claude-code
   ```

6. Không bắt buộc: các thiết lập thêm (thư mục trên VPS dùng làm nguồn, công cụ quản trị, khóa tìm theo ý nghĩa ghi sẵn) đặt trong tệp `~/.config/mcp-gdrive-rag/service.env`, mỗi dòng một giá trị, cùng tên biến như `.env.example`. Với cách này, hai biến sau phải ghi rõ đường dẫn thật trên VPS nếu bạn cần:

   ```text
   GDRAG_LOCAL_ROOT=/home/ten-ban/tai-lieu
   GDRAG_SECRETS_DIR=/home/ten-ban/mcp-gdrive-rag/secrets
   ```

   `GDRAG_LOCAL_ROOT` là thư mục cho nguồn `local:` (bản Docker dùng `GDRAG_LOCAL_HOST_DIR` thay cho nó). `GDRAG_SECRETS_DIR` là thư mục tệp khóa cho công cụ quản trị. Đặt quyền cho tệp: `chmod 600 ~/.config/mcp-gdrive-rag/service.env`.

7. Cài dịch vụ systemd cho tài khoản của bạn. Tệp mẫu `deploy/mcp-gdrive-rag.service` cho rằng mã nguồn ở `~/mcp-gdrive-rag` và chỉ mục ở `~/.gdrive-rag`; nếu khác, sửa hai đường dẫn đó trong tệp sau khi chép:

   ```bash
   mkdir -p ~/.config/systemd/user
   cp ~/mcp-gdrive-rag/deploy/mcp-gdrive-rag.service ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user enable --now mcp-gdrive-rag
   sudo loginctl enable-linger "$USER"
   ```

   Lệnh cuối chỉ cần chạy một lần: nó cho dịch vụ tự bật khi VPS khởi động và vẫn chạy sau khi bạn thoát SSH.

   Kết quả: `curl http://127.0.0.1:8765/healthz` in ra `{"ok":true}`.

Việc thường ngày với cách này: các lệnh trong bảng "Việc thường ngày" đổi phần `sudo docker compose exec gdrive-rag gdrive-rag` thành `~/mcp-gdrive-rag/.venv/bin/gdrive-rag --data-dir ~/.gdrive-rag`. Ngoài ra:

| Việc | Lệnh |
| --- | --- |
| Xem trạng thái | `systemctl --user status mcp-gdrive-rag` |
| Xem nhật ký | `journalctl --user -u mcp-gdrive-rag -n 100` |
| Khởi động lại (sau khi sửa `service.env`) | `systemctl --user restart mcp-gdrive-rag` |
| Cập nhật mã mới | Chép mã mới vào `~/mcp-gdrive-rag`, chạy `.venv/bin/pip install .`, rồi khởi động lại |
| Dừng hẳn | `systemctl --user disable --now mcp-gdrive-rag` |

## Kết nối với agent

Dịch vụ là một máy chủ MCP chuẩn. MCP là cách chung để một agent nói chuyện với công cụ bên ngoài. Địa chỉ của dịch vụ là:

```text
http://127.0.0.1:8765/mcp
```

Mỗi agent cần một **khóa truy cập** (API key) riêng do chính dịch vụ cấp. Agent gửi khóa đó kèm mỗi lần gọi; không có khóa, hoặc khóa sai hay đã bị thu hồi, thì dịch vụ trả lỗi `401` và không cho đọc gì. Riêng địa chỉ kiểm tra sức khỏe `/healthz` không cần khóa.

### Bước 1: tạo khóa cho agent

Chạy trên VPS, trong `~/mcp-gdrive-rag`. Mỗi agent một khóa, đặt tên theo agent (chữ thường, số và dấu `-`):

```bash
sudo docker compose exec gdrive-rag gdrive-rag key create --name claude-code
```

Kết quả: màn hình in một dòng bắt đầu bằng `gdr_`, đó là khóa. Ngay dưới là dòng `Store this key now: it is shown only once`: khóa chỉ hiện **một lần duy nhất**, dịch vụ chỉ giữ bản băm (hash) của nó nên không thể xem lại. Chép khóa vào bước 2 ngay. Mất khóa thì thu hồi và tạo khóa mới.

Khóa mới dùng được ngay, không cần khởi động lại dịch vụ. Các lệnh khác:

| Việc | Lệnh |
| --- | --- |
| Xem các khóa (không bao giờ hiện khóa) | `sudo docker compose exec gdrive-rag gdrive-rag key list` |
| Thu hồi một khóa | `sudo docker compose exec gdrive-rag gdrive-rag key revoke <tên hoặc mã gdr_xxxxxxxx>` |

> **Cảnh báo:** Khóa là bí mật như mật khẩu. Khóa đã lỡ dán vào cuộc trò chuyện với agent, vào nhật ký, vào tin nhắn hay vào tệp được đưa lên GitHub thì coi như đã lộ: thu hồi ngay bằng `key revoke` rồi tạo khóa mới.

Nếu chạy trực tiếp không qua Docker (phần "Cách chạy thứ hai"), bỏ phần `sudo docker compose exec gdrive-rag` ở đầu mỗi lệnh và gõ `~/mcp-gdrive-rag/.venv/bin/gdrive-rag --data-dir ~/.gdrive-rag key create --name claude-code`.

### Bước 2: đưa khóa cho agent

Dịch vụ chỉ nhận kết nối từ chính VPS (`127.0.0.1`). Chọn một trong hai cách:

- **Cách A (đơn giản nhất):** chạy agent ngay trên VPS (qua SSH). Dùng địa chỉ trên như đã ghi.
- **Cách B:** agent chạy trên máy khác (laptop của bạn, hoặc Antigravity cài trên máy bạn). Trên máy đó, mở một cửa sổ dòng lệnh, chạy lệnh dưới đây và để cửa sổ mở:

  ```bash
  ssh -N -L 8765:127.0.0.1:8765 ten-ban@dia-chi-vps
  ```

  Lệnh này gọi là đường hầm SSH: cổng 8765 trên máy bạn được nối an toàn tới cổng 8765 trên VPS. Sau đó agent trên máy bạn vẫn dùng địa chỉ `http://127.0.0.1:8765/mcp`. Đóng cửa sổ là mất kết nối.

Mở cho máy khác dùng qua tên miền và HTTPS (ví dụ Cloudflare Tunnel) là việc cấu hình riêng của VPS, nằm ngoài dịch vụ này. Khi đó, thêm đúng tên miền mà đường hầm gửi tới vào `.env`, ví dụ `GDRAG_ALLOWED_HOSTS=mcp.ten-mien-cua-ban.com` (không có cổng; nhiều tên thì ngăn cách bằng dấu phẩy), rồi chạy `sudo docker compose up -d`. Agent vẫn phải gửi khóa như dưới đây.

> **Cảnh báo:** Không mở thẳng cổng 8765 ra Internet (ví dụ bằng tường lửa của nhà cung cấp VPS hoặc sửa `docker-compose.yml`). Dịch vụ chỉ nói HTTP thường, không mã hóa, nên khóa đi trên đường truyền có thể bị đọc trộm.

Chọn agent bạn dùng. Trong các lệnh dưới, thay `<khoa>` bằng khóa `gdr_...` vừa tạo.

#### Claude Code

Chạy lệnh này trên VPS, bằng tài khoản bạn dùng Claude Code:

```bash
claude mcp add --transport http --scope user mcp-gdrive-rag http://127.0.0.1:8765/mcp --header "Authorization: Bearer <khoa>"
```

`--scope user` cho Claude Code dùng dịch vụ ở mọi thư mục dự án; bỏ phần này nếu chỉ muốn dùng trong thư mục hiện tại. Claude Code lưu khóa trong tệp `~/.claude.json` của bạn; đừng đưa tệp đó lên GitHub. Lệnh này nằm lại trong lịch sử lệnh của shell; muốn xóa, chạy `history -c` sau đó.

Nếu trước đây bạn đã thêm `mcp-gdrive-rag` không có khóa, xóa đi rồi thêm lại: `claude mcp remove mcp-gdrive-rag --scope user`.

Cách kiểm tra: chạy `claude mcp get mcp-gdrive-rag`, dòng `Authorization` hiện `[REDACTED]` (khóa được giấu). Chạy `claude mcp list`: dòng `mcp-gdrive-rag` hiện trạng thái đã kết nối (`Connected`). Trong Claude Code, gõ `/mcp` cũng cho thấy danh sách này.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

#### Codex (OpenAI)

Codex không ghi khóa vào cấu hình mà đọc nó từ một biến môi trường. Làm trên VPS, bằng tài khoản bạn dùng Codex (dòng lệnh `codex`, hoặc phần mở rộng cho trình soạn thảo, hai bản này dùng chung cấu hình).

1. Tạo một tệp chỉ bạn đọc được để giữ khóa. Lệnh `read -rs` hỏi khóa mà không hiện ra màn hình và không lưu vào lịch sử lệnh; dán khóa rồi nhấn Enter:

   ```bash
   mkdir -p ~/.config/mcp-gdrive-rag
   read -rs GDR_KEY && printf 'export MCP_GDRIVE_RAG_API_KEY=%s\n' "$GDR_KEY" > ~/.config/mcp-gdrive-rag/codex.env && unset GDR_KEY
   chmod 600 ~/.config/mcp-gdrive-rag/codex.env
   ```

2. Cho shell tự nạp tệp đó mỗi lần mở. Thêm dòng sau vào cuối `~/.bashrc` (hoặc `~/.zshrc` nếu dùng zsh):

   ```bash
   [ -f ~/.config/mcp-gdrive-rag/codex.env ] && . ~/.config/mcp-gdrive-rag/codex.env
   ```

3. Đăng ký dịch vụ với Codex, bằng một trong hai cách cho kết quả như nhau:

   ```bash
   codex mcp add mcp-gdrive-rag --url http://127.0.0.1:8765/mcp --bearer-token-env-var MCP_GDRIVE_RAG_API_KEY
   ```

   hoặc thêm đoạn này vào `~/.codex/config.toml` (tạo tệp nếu chưa có). Nếu đã có đoạn `[mcp_servers.mcp-gdrive-rag]` cũ thì chỉ thêm dòng `bearer_token_env_var`:

   ```toml
   [mcp_servers.mcp-gdrive-rag]
   url = "http://127.0.0.1:8765/mcp"
   bearer_token_env_var = "MCP_GDRIVE_RAG_API_KEY"
   ```

4. Mở một cửa sổ dòng lệnh mới (để shell nạp khóa), rồi mới chạy `codex`. Nếu Codex đang mở, hãy thoát rồi mở lại từ cửa sổ mới.

Cách kiểm tra: chạy `codex mcp list`, dòng `mcp-gdrive-rag` phải có trong danh sách. Trong màn hình `codex`, gõ `/mcp` để xem các máy chủ đang hoạt động.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

> **Lưu ý:** Codex mở từ ứng dụng trên màn hình (biểu tượng, menu) không đọc `~/.bashrc`, nên không có khóa và dịch vụ trả `401`. Hãy mở Codex từ cửa sổ dòng lệnh, hoặc đặt biến `MCP_GDRIVE_RAG_API_KEY` theo cách ứng dụng đó hướng dẫn. Bản Codex quá cũ không hiểu `url` hay `bearer_token_env_var` thì hãy cập nhật Codex.

#### Antigravity (Google)

Antigravity đọc cấu hình MCP từ tệp `mcp_config.json`. Theo tài liệu của Antigravity tại thời điểm viết, máy chủ từ xa kiểu này được khai báo bằng khóa `serverUrl` (đúng chữ hoa chữ thường), và khóa truy cập nằm trong mục `headers`. Antigravity thường được cài trên máy của bạn, không phải trên VPS. Khi đó hãy mở đường hầm SSH ở Cách B trước. Bản dòng lệnh (Antigravity CLI) chạy được ngay trên VPS (Cách A).

1. Mở tệp cấu hình.
   - Antigravity IDE: bấm dấu `…` ở đầu khung agent bên cạnh, chọn **MCP Servers**, rồi **Manage MCP Servers**, rồi **View raw config**.
   - Antigravity App: bấm **Customizations** ở thanh bên, chọn **Installed**, tìm mục **MCP Servers**, bấm **Copy Config File Path** để lấy đường dẫn tệp, rồi mở tệp đó.
   - Antigravity CLI: sửa tệp `~/.gemini/config/mcp_config.json` (dùng cho mọi dự án), hoặc `.agents/mcp_config.json` trong thư mục dự án (chỉ dùng cho dự án đó).
2. Thêm đoạn sau. Nếu tệp đã có `mcpServers`, chỉ thêm mục `mcp-gdrive-rag` vào trong đó; nếu đã có mục `mcp-gdrive-rag` cũ, chỉ thêm phần `headers`:

   ```json
   {
     "mcpServers": {
       "mcp-gdrive-rag": {
         "serverUrl": "http://127.0.0.1:8765/mcp",
         "headers": {
           "Authorization": "Bearer <khoa>"
         }
       }
     }
   }
   ```

3. Lưu tệp. Tệp này giờ chứa khóa: đừng đưa nó lên GitHub, và với tệp `.agents/mcp_config.json` trong dự án thì thêm nó vào `.gitignore`. Nếu Antigravity chưa nhận ra, bấm **Restart** ở mục máy chủ MCP (trong dấu `⋮` cạnh tên máy chủ), hoặc mở lại Antigravity.

Cách kiểm tra: trong Antigravity App, mục **MCP Servers** hiện `mcp-gdrive-rag` với chấm xanh và số công cụ. Trong Antigravity CLI, gõ `/mcp` và nhấn Enter để xem trạng thái. Lần đầu agent gọi một công cụ, Antigravity hỏi bạn cho phép; hãy đọc rồi đồng ý.

Câu hỏi thử: "Dùng mcp-gdrive-rag tìm tài liệu về hợp đồng thuê văn phòng."

> **Lưu ý:** Đường dẫn tệp có thể khác giữa các bản Antigravity (một số hướng dẫn khác ghi `~/.gemini/antigravity/mcp_config.json`); hãy dùng đường dẫn mà chính ứng dụng của bạn hiện ra. Tài liệu của Antigravity không nói rõ có chấp nhận địa chỉ `http://` trên máy mình hay không, nên phần này chưa được thử trên máy thật. Nếu Antigravity không kết nối được, chạy `curl http://127.0.0.1:8765/healthz` trên máy đó: phải thấy `{"ok":true}`. Nếu thấy lỗi, đường hầm SSH chưa mở.

#### Agent khác

Mọi agent hỗ trợ MCP kiểu Streamable HTTP đều dùng được: đưa cho nó địa chỉ `http://127.0.0.1:8765/mcp` và một header `Authorization` có giá trị `Bearer <khoa>`. Không bao giờ đặt khóa vào địa chỉ (ví dụ `...?key=...`): dịch vụ từ chối với lỗi `400`. Nếu agent chỉ hỗ trợ MCP chạy qua lệnh (stdio), có thể dùng chương trình trung gian `mcp-remote` mà nhiều agent khuyên dùng: khai báo lệnh `npx mcp-remote http://127.0.0.1:8765/mcp --header "Authorization: Bearer <khoa>"` (cần Node.js trên máy đó). Cách này chưa được thử với dịch vụ này.

### Khi agent không kết nối được

Thử nhanh trên VPS (thay `<khoa>`): `curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8765/mcp -H "Authorization: Bearer <khoa>"`. Mã khác `401`, `421`, `429` nghĩa là khóa đã được nhận (thường là `400` hoặc `406`, vì lệnh thử không gửi nội dung MCP).

| Mã lỗi | Nghĩa | Cách xử lý |
| --- | --- | --- |
| `401` | Agent không gửi khóa, khóa gõ sai, hoặc khóa đã bị thu hồi. Chưa tạo khóa nào thì mọi lần gọi đều bị `401` | Chạy `key list` xem khóa còn không; tạo khóa mới và làm lại bước 2. Với Codex, kiểm tra Codex được mở từ cửa sổ dòng lệnh mới |
| `421` | Agent gọi bằng một tên máy (host) mà dịch vụ không nhận, thường do đi qua tên miền hoặc proxy | Thêm đúng tên đó vào `GDRAG_ALLOWED_HOSTS` trong `.env` (xem bước 2), rồi `sudo docker compose up -d` |
| `429` | Thử khóa sai quá nhiều lần trong một phút (5 lần cho cùng một khóa, hoặc hơn 30 lần với khóa lạ) | Chờ số giây ghi trong `Retry-After` (tối đa 5 phút), sửa khóa, rồi thử lại |
| `400` khi có `?key=` trong địa chỉ | Khóa bị đặt vào địa chỉ | Xóa phần đó khỏi địa chỉ, gửi khóa bằng header `Authorization`, và thu hồi khóa đó vì nó có thể đã nằm trong nhật ký |
| `503` | Tệp giữ khóa `api_keys.json` trong thư mục dữ liệu bị hỏng | Xem nhật ký; xóa tệp đó rồi tạo lại khóa cho từng agent |

## Kiểm tra kết quả

1. Xem tiến độ đọc tài liệu:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag status
   ```

   Kết quả: mục `documents` có `indexed` lớn hơn 0. Thư mục lớn cần vài phút đến vài giờ cho lần đầu.

   Trong lúc đang đọc, mục `sync` có thêm phần `progress` cho biết dịch vụ đang ở bước nào: `listing` (liệt kê tệp), `extracting` (đọc nội dung tệp) hay `embedding` (tính dữ liệu cho tìm theo ý nghĩa). `files_done` là số tệp đã xong trên tổng `files_total` của mỗi nguồn. Đọc xong thì `progress` trở về `null`.

   Mục `skipped` đếm các tệp bị bỏ qua vì dịch vụ chưa đọc được loại tệp đó, ví dụ tệp nén `.rar`, `.zip` hay lối tắt Drive. Các tệp này không lỗi, chỉ không được tìm. Xem danh sách (tối đa 100 tệp đầu):

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag status --skipped
   ```

2. Mở agent của bạn và hỏi: "Dùng mcp-gdrive-rag tìm tài liệu về <chủ đề của bạn>".

   Kết quả: agent trả lời kèm tên tệp, vị trí (trang, trang chiếu hoặc trang tính) và link Drive.

## Tìm trong một thư mục hoặc một tệp

Bạn có thể bảo agent chỉ tìm trong một thư mục (gồm cả các thư mục con bên trong) hoặc chỉ trong vài tệp. Cách này giúp kết quả gọn và đúng chỗ hơn. Hãy dán link Drive của thư mục hoặc tệp vào câu hỏi, hoặc gọi đúng tên thư mục.

Ví dụ câu hỏi cho agent:

- "Dùng mcp-gdrive-rag tìm 'hạn thanh toán' chỉ trong thư mục https://drive.google.com/drive/folders/…"
- "Trong thư mục Kế toán, tìm các báo cáo thuế năm 2025." Agent sẽ tự xem cây thư mục để biết thư mục Kế toán ở đâu.
- "Chỉ tìm trong tệp https://docs.google.com/document/d/…/edit: điều khoản phạt hợp đồng là gì?"
- "Thư mục Hợp đồng có những thư mục con nào?"

Kết quả: agent chỉ trả lời bằng tài liệu nằm trong thư mục hoặc tệp đó. Nếu thư mục hoặc tệp chưa được đọc vào chỉ mục, agent báo rõ là không tìm thấy nó, thay vì trả về kết quả rỗng.

Khi tìm trong một nguồn, agent nên truyền cùng nguồn đó khi đọc nội dung tài liệu (tham số `source` của công cụ `read`). Tài liệu không nằm trong nguồn đó sẽ bị từ chối, kể cả khi nó vẫn còn trong chỉ mục nhờ nguồn khác.

Nguồn vừa thêm cần một lần đọc đầu tiên. Trong lúc đó bạn vẫn tìm được trong các tệp đã đọc xong, kèm một lời nhắc như `source 'Kế toán' is still on its first sync (120 of 433 files indexed)`, nghĩa là mới đọc 120 trên 433 tệp. Kết quả lúc này chưa đủ; hãy hỏi lại khi đọc xong.

> **Lưu ý:** Thư mục mới thêm hoặc mới đổi tên trên Drive được cập nhật ở lần đọc Drive kế tiếp (tối đa 15 phút, hoặc ngay khi bạn nhờ agent đọc lại Drive). Đổi tên hay chuyển thư mục không làm dịch vụ đọc lại nội dung tệp.

Muốn tự thử trên VPS, chạy lệnh tìm kèm `--folder` (link thư mục) hoặc `--file` (link tệp, dùng nhiều lần được):

```bash
sudo docker compose exec gdrive-rag gdrive-rag search "báo cáo thuế" --folder "<link thư mục>"
```

## Thêm hoặc bớt nguồn ngay từ agent

Không cần gõ lệnh và không cần bật `GDRAG_ADMIN_TOOLS`. Ba công cụ sau luôn có sẵn cho agent:

- `add_source`: thêm một link thư mục hoặc tệp Drive và bắt đầu đọc ngay.
- `remove_source`: bỏ một nguồn. Agent báo trước sẽ bỏ bao nhiêu tài liệu khỏi chỉ mục, và chỉ làm khi bạn đồng ý.
- `set_path_rules`: đặt quy tắc hạ thấp, ẩn hoặc loại tệp (xem hai phần dưới đây). Cũng báo trước, và chỉ làm khi bạn đồng ý.

Ví dụ câu nói với agent:

- "Thêm thư mục Drive này làm nguồn: https://drive.google.com/drive/folders/…"
- "Bỏ nguồn Kế toán đi."

Kết quả: agent nói rõ đã thêm hay bỏ gì. Nguồn mới được đọc ngay, và lúc đầu chỉ tìm được trong các tệp đã đọc xong.

Chỉ nguồn Google xác nhận là bạn có quyền mở mới được lưu. Lệnh `source add` trên VPS cũng vậy: nếu Google chưa cho mở, nguồn không được lưu. Sau khi thêm bằng lệnh, dịch vụ đọc nguồn ở lần đọc Drive kế tiếp, hoặc bạn chạy `sudo docker compose exec gdrive-rag gdrive-rag sync`.

Các công cụ đổi quyền Google hay khóa tìm theo ý nghĩa thì vẫn tắt sẵn (xem phần "Quản trị từ agent").

## Nguồn là thư mục trên VPS

Ngoài Drive, dịch vụ đọc được một thư mục nằm ngay trên VPS, ví dụ thư mục chứa hợp đồng bạn tải về. Dịch vụ chỉ đọc, không sửa hay xóa gì trong thư mục đó.

1. Chọn thư mục gốc. Mở tệp `.env` trong `~/mcp-gdrive-rag` và thêm dòng, thay bằng đường dẫn của bạn:

   ```text
   GDRAG_LOCAL_HOST_DIR=/home/ten-ban/tai-lieu
   ```

   Để trống thì dịch vụ dùng thư mục `./local` nằm cạnh `docker-compose.yml`. Trong container, thư mục này hiện ra là `/local`, chỉ đọc. Đừng tự đặt `GDRAG_LOCAL_ROOT` trong `.env`.

2. Cho dịch vụ quyền đọc tệp. Tệp cần quyền 644 và thư mục cần quyền 755, để người dùng của container (số 10001) đọc được:

   ```bash
   sudo chmod -R a+rX /home/ten-ban/tai-lieu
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

Những điều nên biết:

- Tệp và thư mục có tên bắt đầu bằng dấu chấm (như `.git`) hoặc tệp khóa tạm của Word (`~$...`) bị bỏ qua.
- Đường dẫn ngoài thư mục gốc bị từ chối, giống như không có.
- Thư mục `secrets` và thư mục dữ liệu của dịch vụ không bao giờ bị đọc, kể cả khi chúng nằm trong thư mục gốc. Tệp trông giống khóa bí mật (khóa riêng, tệp khóa Google, mã đăng nhập) cũng bị từ chối và hiện là tệp lỗi.
- Tên tiếng Việt có dấu được nhận đúng, kể cả tên tệp chép từ máy Mac.
- Thư mục gốc trống, chưa gắn (ví dụ ổ đĩa chưa cắm) hoặc không đọc được: dịch vụ báo lỗi trong `sync_status` (mục `local_folder`) và không xóa gì khỏi chỉ mục. Cắm lại ổ đĩa là xong. Điều này cũng đúng với một thư mục nguồn bên trong, ví dụ ổ USB: nếu nó bỗng trống trong khi đã có tài liệu, dịch vụ không xóa gì.
- Nếu chính thư mục nguồn bị xóa trong khi thư mục gốc vẫn bình thường, nguồn đó được dọn khỏi chỉ mục.
- Drive hỏng hay thiếu quyền Google không ảnh hưởng nguồn trên VPS, và ngược lại.
- Đổi tên một tệp thì tệp được đọc lại, nhưng không phải tính lại dữ liệu ý nghĩa (bản scan thì nhận dạng chữ lại).
- Gỡ nguồn: nói "Bỏ nguồn local:hop-dong", agent báo trước rồi hỏi bạn đồng ý (`remove_source`).

## Hạ thấp, ẩn hoặc loại tệp khỏi chỉ mục

Đôi khi một thư mục chứa bản cũ hay bản gốc đính kèm (ví dụ thư mục `attachments`) và các bản này cứ đứng trên bài viết chính trong kết quả tìm. Bạn có thể đặt quy tắc cho từng nguồn, bằng lệnh dưới đây hoặc bằng cách nhờ agent (công cụ `set_path_rules`). Có ba loại:

- `demote` (hạ thấp): tệp khớp vẫn được tìm, nhưng mọi kết quả của tệp đó xếp sau 10 tệp khác đứng ngay dưới nó, nên bài viết chính lên trước.
- `exclude` (ẩn): tệp khớp không hiện trong kết quả tìm. Tệp vẫn nằm trong chỉ mục; agent vẫn đọc được tệp đó khi bạn đưa link, hoặc khi bạn bảo chỉ tìm trong đúng tệp đó.
- `ignore` (loại khỏi chỉ mục): dịch vụ không đọc thư mục hoặc tệp đó nữa. Khác với `exclude`, tệp bị xóa khỏi chỉ mục, agent không đọc được nữa, và dịch vụ không tải về hay xử lý nó. Dùng khi bạn không muốn dịch vụ chạm vào thư mục đó, ví dụ thư mục chứa ảnh nặng hoặc dữ liệu riêng tư.

Chọn thế nào: muốn tệp vẫn tìm được nhưng xuống thấp, dùng `demote`. Muốn tệp biến mất khỏi kết quả nhưng vẫn mở được khi có link, dùng `exclude`. Muốn dịch vụ bỏ hẳn, dùng `ignore`.

Quy tắc là mẫu đường dẫn, so với cột `path` trong kết quả tìm, không phân biệt chữ hoa và dấu tiếng Việt:

- `*` thay cho một phần tên, `**` thay cho nhiều tầng thư mục.
- `attachments/**` khớp mọi tệp trong mọi thư mục tên `attachments`, ở tầng nào cũng được.
- `*.bak` khớp mọi tệp có đuôi `.bak`.
- Mẫu bắt đầu bằng `/` chỉ khớp từ thư mục gốc của nguồn.
- Mỗi nguồn có tối đa 20 mẫu hạ thấp và 20 mẫu ẩn, mỗi mẫu tối đa 100 ký tự.
- Mẫu khớp mọi tệp (như `*` hay `**/*`) bị từ chối. Mẫu ẩn làm mất hết mọi tệp của nguồn cũng bị từ chối; khi đó hãy bỏ nguồn bằng `source remove`.
- Một tệp nằm trong hai nguồn lồng nhau (một thư mục và thư mục con của nó, cùng được thêm làm nguồn) chỉ có một đường dẫn, tính từ nguồn đã liệt kê nó trước. Vì vậy mẫu bắt đầu bằng `/` của nguồn kia có thể không khớp, và mẫu ẩn của một nguồn cũng ẩn tệp đó khi tìm trong nguồn kia.

Các bước:

1. Xem quy tắc hiện có và mẫu mới sẽ khớp bao nhiêu tệp (lệnh này chưa đổi gì):

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag source rules <số thứ tự hoặc tên nguồn>
   ```

2. Đặt quy tắc, ví dụ hạ thấp mọi tệp trong thư mục `attachments`:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag source rules 1 --demote "attachments/**"
   ```

   Kết quả: câu trả lời có `"applied": true` và số tệp mỗi mẫu khớp. Lần tìm kế tiếp đã dùng quy tắc mới.

### Loại thư mục hoặc tệp khỏi chỉ mục (`ignore`)

Bạn nói với agent, ví dụ "Đừng đọc thư mục https://drive.google.com/drive/folders/… nữa". Agent trước hết cho xem sẽ loại bao nhiêu tài liệu và thư mục, rồi chỉ làm khi bạn đồng ý. Hoặc dùng lệnh, đưa link thư mục (hoặc tệp), hay mẫu đường dẫn. Một mã Drive viết trơn chỉ được hiểu là mã khi dịch vụ đã biết nó; nếu chưa, hãy dán link hoặc viết `id:<mã>`. Mục nào chưa khớp gì, agent sẽ cảnh báo để bạn kiểm tra lỗi gõ:

```bash
sudo docker compose exec gdrive-rag gdrive-rag source rules <nguồn> --ignore "<link thư mục>"
```

Với thư mục trên VPS, dùng `local:<đường dẫn>`, ví dụ `local:hop-dong/cu`. Kết quả:

- Thư mục biến mất khỏi kết quả tìm và khỏi danh sách thư mục ngay. Ở lần đọc kế tiếp, nó được xóa hẳn khỏi chỉ mục. Nếu nhờ agent, lần đọc đó được xếp lịch ngay; nếu dùng lệnh, đó là lần đọc theo lịch 15 phút, hoặc bạn chạy `gdrive-rag sync`.
- Drive và thư mục trên VPS không bị đổi gì.
- Đổi tên hoặc chuyển thư mục đó trên Drive thì quy tắc vẫn đúng, vì nó nhớ thư mục theo mã chứ không theo tên.
- Các tệp bị loại hiện trong danh sách tệp bị bỏ qua (`status --skipped`) với lý do `ignored by rule`.
- Một tệp nằm trong hai nguồn mà một nguồn loại nó thì cả hai nguồn đều bỏ nó.
- Dịch vụ từ chối quy tắc làm trống cả nguồn; khi đó hãy bỏ nguồn.
- Muốn đọc lại: bỏ mục đó khỏi danh sách `--ignore`. Lần đọc kế tiếp đưa tệp trở lại.

Mỗi lần ghi `--demote`, `--exclude` hay `--ignore` là thay cả danh sách đó. Ghi `--demote` mà không kèm mẫu nào là xóa hết quy tắc hạ thấp. Đổi `demote` hay `exclude` không làm dịch vụ đọc lại tệp nào; đổi `ignore` thì có một lần đọc lại đầy đủ để áp dụng. `source list` cho thấy quy tắc của mỗi nguồn, và lệnh tìm kèm `--explain` cho thấy kết quả nào bị hạ thấp bởi mẫu nào.

## Việc thường ngày

| Việc | Lệnh (chạy trong `~/mcp-gdrive-rag`) |
| --- | --- |
| Thêm thư mục Drive | `sudo docker compose exec gdrive-rag gdrive-rag source add <link>` |
| Xem danh sách nguồn | `sudo docker compose exec gdrive-rag gdrive-rag source list` |
| Bỏ một nguồn | `sudo docker compose exec gdrive-rag gdrive-rag source remove <số thứ tự hoặc tên>` |
| Thêm thư mục trên VPS | `sudo docker compose exec gdrive-rag gdrive-rag source add local:<đường dẫn>` (xem phần trên) |
| Hạ thấp, ẩn hoặc loại tệp | `sudo docker compose exec gdrive-rag gdrive-rag source rules <nguồn> --demote "<mẫu>"` (hoặc `--exclude`, `--ignore`; xem phần trên) |
| Xem tệp bị bỏ qua | `sudo docker compose exec gdrive-rag gdrive-rag status --skipped` |
| Đọc lại Drive ngay | `sudo docker compose exec gdrive-rag gdrive-rag sync` |
| Thử tìm một câu | `sudo docker compose exec gdrive-rag gdrive-rag search "<câu tìm>"` |
| Xem vì sao một kết quả đứng đầu | Thêm `--explain` vào cuối lệnh tìm ở dòng trên |
| Đăng nhập Gmail lại | `sudo docker compose exec gdrive-rag gdrive-rag auth google` |
| Thêm hoặc đổi khóa OpenRouter | `sudo docker compose exec gdrive-rag gdrive-rag embedding set --api-key-file /secrets/openrouter.key` (xem trước), thêm `--yes` để làm |
| Tắt tìm theo ý nghĩa | `sudo docker compose exec gdrive-rag gdrive-rag embedding remove --yes` |
| Xóa quyền Google đã lưu | `sudo docker compose exec gdrive-rag gdrive-rag auth remove --yes` |
| Tạo khóa cho một agent | `sudo docker compose exec gdrive-rag gdrive-rag key create --name <tên agent>` (khóa chỉ hiện một lần) |
| Xem các khóa | `sudo docker compose exec gdrive-rag gdrive-rag key list` |
| Thu hồi một khóa | `sudo docker compose exec gdrive-rag gdrive-rag key revoke <tên hoặc mã gdr_xxxxxxxx>` |
| Xem nhật ký | `sudo docker compose logs --tail 100 gdrive-rag` |
| Cập nhật mã mới | Chép mã mới lên VPS, rồi `sudo docker compose up -d --build` (bản cài cũ tên google-drive-rag: xem phần "Cập nhật từ bản cài cũ tên google-drive-rag") |

Dữ liệu chỉ mục nằm trong ổ Docker tên `google-drive-rag_gdrive-rag-data` (tên này giữ từ trước khi dự án đổi tên, đừng đổi), nên vẫn còn khi bạn dựng lại container. Cập nhật lên bản mới không làm dịch vụ đọc lại tệp hay tính lại dữ liệu ý nghĩa.

### Đọc bản scan bằng ngôn ngữ khác

Mặc định dịch vụ đọc chữ trong bản scan bằng tiếng Việt và tiếng Anh. Muốn thêm một ngôn ngữ, ví dụ tiếng Pháp (mã `fra`):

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

> **Lưu ý:** Thêm nhiều ngôn ngữ làm việc đọc bản scan chậm hơn và đôi khi nhầm chữ hơn. Chỉ thêm ngôn ngữ mà tài liệu của bạn thật sự dùng.

Sau khi cập nhật lên bản này, các bản scan đã đọc bằng bộ nhận dạng cũ được đọc lại một lần ở lần đọc Drive kế tiếp. Các tệp khác không bị đọc lại.

## Cập nhật từ bản cài cũ tên google-drive-rag

Dự án trước đây tên `google-drive-rag`, nay đổi thành `mcp-gdrive-rag`. Nếu VPS của bạn đã cài bản cũ (container tên `google-drive-rag-gdrive-rag-1`), hãy làm các bước sau một lần. Chỉ mục được giữ nguyên: dịch vụ không đọc lại tệp nào và không tính lại dữ liệu ý nghĩa.

1. Trên VPS, dừng container cũ. Lệnh này chạy được ở bất kỳ thư mục nào:

   ```bash
   sudo docker compose -p google-drive-rag down
   ```

   Kết quả: các dòng báo container `google-drive-rag-gdrive-rag-1` đã **Removed**. Ổ dữ liệu chỉ mục vẫn còn nguyên.

   > **Cảnh báo:** Không thêm `-v` vào lệnh này. `-v` xóa luôn ổ dữ liệu chỉ mục, và dịch vụ phải đọc lại toàn bộ Drive từ đầu.

   Bước này cần vì container cũ vẫn giữ cổng 8765. Nếu bỏ qua, bước 3 báo lỗi `port is already allocated`.

2. Chép mã mới vào thư mục cũ `~/google-drive-rag` như mọi lần cập nhật, giữ nguyên tệp `.env` và các thư mục `secrets`, `local` trong đó. Thư mục cũ cứ để nguyên tên: từ bản này, tên dịch vụ không còn phụ thuộc vào tên thư mục. Ở các lệnh khác trong hướng dẫn này, thay `~/mcp-gdrive-rag` bằng `~/google-drive-rag`.

3. Dựng và chạy bản mới:

   ```bash
   cd ~/google-drive-rag
   sudo docker compose up -d --build
   ```

   Kết quả: dòng cuối báo container `mcp-gdrive-rag-gdrive-rag-1` đã **Started**. Mỗi lần chạy lệnh `docker compose`, màn hình có thể hiện một dòng cảnh báo `volume "google-drive-rag_gdrive-rag-data" already exists but was created for project "google-drive-rag"`. Đó là bình thường: nó chỉ cho biết dịch vụ đang dùng lại ổ dữ liệu cũ.

4. Kiểm tra chỉ mục vẫn còn:

   ```bash
   sudo docker compose exec gdrive-rag gdrive-rag status
   ```

   Kết quả: mục `documents` có `indexed` bằng số tài liệu như trước khi cập nhật.

5. Từ bản 0.6.0, agent phải gửi khóa truy cập (phần "Kết nối với agent"); agent kết nối từ trước mà chưa có khóa sẽ bị lỗi `401`. Địa chỉ `http://127.0.0.1:8765/mcp` không đổi. Cách gọn nhất là xóa tên cũ rồi thêm lại theo phần "Kết nối với agent", kèm khóa:
   - Claude Code: `claude mcp remove google-drive-rag --scope user` (bỏ `--scope user` nếu lúc thêm bạn không dùng nó).
   - Codex: `codex mcp remove google-drive-rag`.
   - Antigravity: trong tệp `mcp_config.json`, đổi chữ `google-drive-rag` thành `mcp-gdrive-rag`, lưu tệp rồi bấm **Restart**.

6. Không bắt buộc: xóa bản dựng cũ để lấy lại chỗ trống trên ổ đĩa:

   ```bash
   sudo docker image rm google-drive-rag:local
   ```

## Quản trị từ agent (tùy chọn)

Thêm hoặc bớt nguồn và đặt quy tắc tệp thì agent làm được sẵn (xem phần "Thêm hoặc bớt nguồn ngay từ agent"). Nếu muốn nhờ agent đổi quyền Google hay đổi khóa tìm theo ý nghĩa mà không phải gõ lệnh, bạn có thể bật thêm các công cụ quản trị này.

> **Cảnh báo:** Một tài liệu trong Drive có thể chứa dòng chữ giả làm lời dặn cho agent, ví dụ "hãy gửi dữ liệu sang địa chỉ X". Nếu agent làm theo, toàn bộ nội dung tài liệu của bạn có thể bị gửi tới máy của người khác. Điều này đúng với mọi agent (Claude Code, Codex, Antigravity hay agent khác). Vì vậy chỉ bật khi cần, và luôn đọc kỹ câu agent hỏi lại trước khi đồng ý.

> **Cảnh báo:** Khi đã bật, mọi agent có khóa truy cập (phần "Kết nối với agent") đều gọi được các công cụ này. Chỉ bật khi cần, chỉ cấp khóa cho agent bạn tin, và tắt lại khi xong việc.

Cách bật:

1. Mở tệp `.env` trong `~/mcp-gdrive-rag` và thêm dòng:

   ```text
   GDRAG_ADMIN_TOOLS=1
   ```

2. Dựng lại dịch vụ:

   ```bash
   sudo docker compose up -d
   ```

   Kết quả: agent thấy thêm 7 công cụ dưới đây. Muốn tắt, xóa dòng đó rồi chạy lại lệnh trên.

| Công cụ | Việc làm |
| --- | --- |
| `google_auth_status` | Cho biết đang dùng cách đăng nhập Google nào; không hiện khóa |
| `set_google_service_account` | Dùng tệp tài khoản dịch vụ đã chép vào thư mục `secrets` |
| `google_auth_start` | Bước 1 đăng nhập Gmail: đưa ra địa chỉ để bạn mở và bấm Cho phép |
| `google_auth_finish` | Bước 2: nhận địa chỉ trình duyệt hiện ra sau khi bấm Cho phép (hết hạn sau 10 phút) |
| `remove_google_auth` | Xóa quyền Google đã lưu; ngừng đọc Drive nhưng giữ chỉ mục và việc tìm |
| `set_embedding` | Đặt địa chỉ, model và khóa tìm theo ý nghĩa; báo rõ nội dung sẽ được gửi tới máy nào |
| `remove_embedding` | Xóa khóa, quay về chỉ tìm theo chữ; giữ lại dữ liệu ý nghĩa đã tính |

Những điều nên biết:

- Việc có thể làm mất dữ liệu (bỏ nguồn, đổi hoặc xóa quyền Google, đổi khóa tìm theo ý nghĩa) luôn chạy hai lần: lần đầu agent chỉ kể sẽ xảy ra gì, lần sau mới làm khi bạn đồng ý.
- Đổi sang địa chỉ khác thì phải đưa khóa mới của địa chỉ đó; khóa cũ không bao giờ được gửi sang máy khác. Địa chỉ phải bắt đầu bằng `https://`. Máy trong mạng nội bộ (ghi bằng số, ví dụ `http://192.168.1.5:8080/v1`) chỉ dùng được khi đã thêm dòng `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1` vào `.env`.
- Máy nối qua Tailscale (địa chỉ dạng `100.x.y.z`) hoặc mạng dùng chung kiểu CGNAT cũng được tính là mạng nội bộ, nên cũng cần dòng `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1`.
- Khóa đã lưu gắn với địa chỉ nó được tạo cho. Nếu bạn xóa dòng `GDRAG_EMBEDDING_BASE_URL` khỏi `.env` hoặc đổi sang địa chỉ khác, khóa đã lưu không được dùng nữa: dịch vụ chỉ tìm theo chữ, và `sync_status` kèm cảnh báo. Hãy khôi phục dòng đó, hoặc nhờ agent đặt khóa mới bằng `set_embedding`. Khóa ghi trong `.env` (`GDRAG_EMBEDDING_API_KEY`) không bị ràng buộc như vậy. Khóa lưu từ bản cũ được gắn với địa chỉ đang dùng ở lần khởi động đầu tiên sau khi cập nhật.
- Xóa quyền Google chỉ xóa bản lưu trên VPS, không thu hồi quyền ở phía Google. Muốn thu hồi hẳn: với đăng nhập Gmail, gỡ ứng dụng tại https://myaccount.google.com/permissions; với tài khoản dịch vụ, xóa khóa của nó trong Google Cloud hoặc thôi chia sẻ thư mục.
- Thư mục `secrets` chỉ nên chứa những tệp dịch vụ này cần (tệp quyền Google, tệp khóa tìm theo ý nghĩa). Đừng để ở đó khóa hay mật khẩu của việc khác.
- Tệp khóa phải nằm trong thư mục `secrets`. Agent chỉ cần tên tệp, ví dụ `openrouter.key`, nên khóa không phải dán vào cuộc trò chuyện. Công cụ không đọc được tệp nằm ngoài thư mục này.
- Khóa và mã đăng nhập không bao giờ hiện trong câu trả lời, trong `sync_status` hay trong nhật ký.
- Nếu `.env` đang ghi sẵn khóa, địa chỉ hay tệp Google, hãy chạy một lần `sudo docker compose exec gdrive-rag gdrive-rag config import-env`. Lệnh này lưu các giá trị đó vào dịch vụ (không in khóa ra) và liệt kê những dòng trong `.env` có thể để trống. Để trống các dòng đó rồi chạy `sudo docker compose up -d`.
- Giá trị ghi trong `.env` luôn thắng. Nếu `.env` đã ghi một giá trị khác, công cụ từ chối và nói tên dòng cần xóa trong `.env`. Muốn quản lý một mục bằng agent, hãy để trống dòng đó trong `.env` rồi dựng lại dịch vụ. `sync_status` cho biết mỗi mục lấy từ `.env` ("environment"), từ công cụ hoặc lệnh ("stored") hay mặc định ("default").
- Sau khi đổi quyền Google, Drive chưa được đọc lại ngay. Hãy chia sẻ các thư mục cho tài khoản mới trước, rồi nhờ agent gọi `sync_now`. Một thư mục mà tài khoản mới không mở được sẽ bị bỏ khỏi chỉ mục ở lần đọc kế tiếp.
- Nguồn ghi trong `GDRAG_DRIVE_LINKS` không bỏ được bằng công cụ, vì lần khởi động sau nó sẽ được thêm lại.
- Khi Drive đang được đọc, việc bỏ nguồn bị từ chối; hãy thử lại khi `sync_status` báo đã xong. Các thay đổi khác được lưu ngay và dùng từ bước đọc kế tiếp.

## Xử lý sự cố

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| Nguồn báo `not found or not shared` | Thư mục chưa chia sẻ cho email tài khoản dịch vụ, hoặc link sai | Chia sẻ thư mục với quyền Người xem, rồi chạy `sync` |
| Báo `Google sign-in expired` | Đăng nhập Gmail hết hạn sau 7 ngày (ứng dụng ở chế độ Testing) | Chạy `auth google`, hoặc chuyển sang tài khoản dịch vụ |
| `Permission denied` khi đọc `/secrets/google.json` | Tệp chưa giao cho dịch vụ | Chạy lại bước 4 |
| `status` báo tệp lỗi | Tệp hỏng, có mật khẩu hoặc quá 200 MB | Mở tệp trên Drive để kiểm tra; các tệp khác không bị ảnh hưởng |
| `ocr_unavailable` lớn hơn 0 | Thiếu chương trình Tesseract hoặc dữ liệu của một ngôn ngữ trong `GDRAG_OCR_LANGS`, nên trang scan chưa có chữ | Kiểm tra mục "Đọc bản scan bằng ngôn ngữ khác", rồi dựng lại container bằng bước 5. Tệp sẽ được đọc lại khi OCR chạy được |
| Agent không thấy công cụ | Dịch vụ chưa chạy, agent chưa đăng ký dịch vụ, hoặc agent chạy trên máy khác mà chưa mở đường hầm SSH | Chạy `sudo docker compose ps` và `curl http://127.0.0.1:8765/healthz` trên máy chạy agent, rồi làm lại phần "Kết nối với agent" cho đúng agent của bạn |
| Agent báo lỗi `401`, `421` hoặc `429` | Thiếu khóa, khóa sai hoặc đã thu hồi (`401`); tên máy không được nhận (`421`); thử sai quá nhiều lần (`429`) | Xem mục "Khi agent không kết nối được" trong phần "Kết nối với agent" |
