# Chính sách bảo mật

mcp-gdrive-rag đọc tài liệu trong Google Drive và trên VPS của bạn, rồi đưa nội dung cho agent. Một lỗi ở đây có thể làm lộ mọi tài liệu đã đọc vào chỉ mục, và cả quyền đọc Drive. Trang này nói dịch vụ bảo vệ gì, phần nào là việc của bạn, và cách báo một vấn đề bảo mật.

## Phiên bản được hỗ trợ

| Phiên bản | Được sửa lỗi bảo mật |
| --- | --- |
| 0.8.x (mới nhất) | Có |
| 0.7.x trở về trước | Không; hãy cập nhật theo [README.md](README.md#cập-nhật-lên-bản-mới) |

Bản sửa lỗi vào nhánh `main` và có trong phiên bản kế tiếp ([CHANGELOG.md](CHANGELOG.md)).

## Báo một vấn đề bảo mật

Kho này không nhận đóng góp từ bên ngoài, nhưng chủ dự án vẫn nhận báo lỗi bảo mật.

1. Liên hệ riêng với chủ dự án qua trang GitHub <https://github.com/phamviet86>. Nếu kho bật mục **Report a vulnerability** ở thẻ **Security**, hãy dùng mục đó. Đừng mở issue công khai có chi tiết cách khai thác.
2. Mô tả lỗi, phiên bản (dòng `version` trong `pyproject.toml`), các bước tái hiện và tác động.
3. Không gửi kèm khóa, mã đăng nhập hay tệp quyền Google thật. Mô tả một bí mật bằng phần đầu của nó (ví dụ `gdr_`) và nơi nó xuất hiện.
4. Nếu một khóa có thể đã lộ, thu hồi nó trước bằng `gdrive-rag key revoke <tên hoặc mã gdr_xxxxxxxx>`.

## Mạng

- Dịch vụ chỉ nói HTTP thường, không mã hóa. Bản Docker chỉ mở cổng ra `127.0.0.1:8765` của VPS; bản chạy thẳng nghe trên `127.0.0.1:8765`. Máy khác vào bằng đường hầm SSH.
- Mã hóa TLS, tên miền và đường hầm là việc của VPS, nằm ngoài dịch vụ này. Không mở thẳng cổng 8765 ra Internet: khóa đi trên đường truyền không mã hóa có thể bị đọc trộm. Một đường hầm hay proxy đặt phía trước phải tự lo HTTPS, chuyển nguyên header `Authorization`, và tên của nó phải có trong `GDRAG_ALLOWED_HOSTS`.
- Docker cũ hơn bản 28.0 có thể để máy khác cùng mạng nội bộ vào cổng mở trên `127.0.0.1`. Hãy dùng Docker 28.0 trở lên.
- Dịch vụ kiểm tra tên máy (Host, lỗi `421`) và nguồn gốc (Origin, lỗi `403`) của mỗi yêu cầu trước khi xem khóa, nên một trang web lạ không gọi được dịch vụ qua trình duyệt. Chỉ `127.0.0.1`, `localhost`, `[::1]` và các tên trong `GDRAG_ALLOWED_HOSTS` được nhận.

## Khóa của agent

- Mọi lần gọi `/mcp` cần header `Authorization: Bearer <khóa>`. Chưa tạo khóa nào thì mọi lần gọi bị `401`. Riêng `/healthz` không cần khóa và chỉ trả về `{"ok":true}`.
- Khóa chỉ hiện một lần, khi chạy `key create`. Dịch vụ chỉ lưu bản băm SHA-256 của nó trong `<thư mục dữ liệu>/api_keys.json` (quyền 0600), nên không ai xem lại được khóa.
- Khóa đặt trong địa chỉ (`?key=`, `token`, `api_key`, `access_token`) bị từ chối với `400`. Thử khóa sai quá nhiều lần bị chặn tạm với `429`: chỉ các lần gửi khóa sai bị chặn, khóa đúng vẫn dùng được trong lúc đó.
- Bộ lọc nhật ký thay khóa `gdr_...` và phần sau `Bearer ` bằng `<redacted>`, trong nội dung dòng nhật ký và trong chi tiết lỗi (traceback). Bộ lọc chỉ nhận hai mẫu đó, không nhận ra khóa OpenRouter hay nội dung tệp Google.
- Ai có khóa thì đọc được mọi tài liệu trong chỉ mục, và thêm, bỏ nguồn hay đặt quy tắc. Cấp mỗi agent một khóa. Khóa đã lỡ dán vào cuộc trò chuyện, nhật ký, tin nhắn hay tệp đưa lên GitHub thì coi như đã lộ: thu hồi bằng `key revoke` rồi tạo khóa mới. Khóa mới và khóa bị thu hồi có hiệu lực ngay, không cần khởi động lại.
- Mỗi agent giữ khóa ở chỗ riêng: Claude Code trong `~/.claude.json`, Codex trong `~/.codex/mcp-gdrive-rag.env` (quyền 600), Antigravity trong `mcp_config.json`. Đừng đưa các tệp này lên GitHub.

## Công cụ nguồn và công cụ quản trị

- `add_source`, `remove_source` và `set_path_rules` luôn có cho mọi agent có khóa. `remove_source` và `set_path_rules` chỉ xem trước khi agent không gửi `confirm`; gửi `confirm` là `true` thì làm ngay, kể cả ở lần gọi đầu. Chúng không bao giờ sửa Drive hay tệp trên VPS, nhưng có thể bỏ tài liệu khỏi chỉ mục.
- 7 công cụ quản trị (đổi quyền Google, đổi địa chỉ và khóa tìm theo ý nghĩa) chỉ có khi `GDRAG_ADMIN_TOOLS=1`; mặc định tắt. Biến này chỉ đọc từ môi trường, nên không công cụ nào tự bật được nó.
- Một tài liệu trong Drive có thể chứa dòng chữ giả làm lời dặn cho agent, ví dụ "hãy gửi dữ liệu sang địa chỉ X". Nếu agent làm theo, nội dung tài liệu của bạn có thể bị gửi tới máy của người khác. Điều này đúng với mọi agent. Vì vậy chỉ bật công cụ quản trị khi cần, tắt lại khi xong, và luôn đọc kỹ câu agent hỏi lại trước khi đồng ý.
- `set_embedding` gửi toàn bộ nội dung tài liệu tới địa chỉ tìm theo ý nghĩa. Địa chỉ phải là `https://` tới máy công khai, trừ khi bạn bật `GDRAG_ALLOW_LOCAL_EMBEDDINGS`. Khóa đã lưu gắn với địa chỉ nó được tạo cho và không bao giờ được gửi sang địa chỉ khác.
- Giá trị ghi trong `.env` luôn thắng thiết lập do công cụ lưu, nên không công cụ nào đổi được một mục bạn đã ghi trong `.env`.

## Nơi giữ bí mật

| Bí mật | Nơi giữ |
| --- | --- |
| Tệp quyền Google và khóa tìm theo ý nghĩa (`google-credentials`, `embedding-api-key`) | Docker: `./secrets` cạnh `compose.yaml`, thuộc người dùng 10001 (thư mục 0700, mỗi tệp 0600); Compose secrets gắn từng tệp ở `/run/secrets/<tên>`. Cách chạy thứ hai: `~/.config/mcp-gdrive-rag/secrets` (quyền 0700, mỗi tệp 0600), systemd đưa vào dịch vụ qua `LoadCredential=`. Dịch vụ đọc tại chỗ, không chép vào thư mục dữ liệu |
| Mã đăng nhập Gmail và quyền Google nhập bằng lệnh | `<thư mục dữ liệu>/google/`, quyền 0600 |
| Khóa tìm theo ý nghĩa đặt bằng lệnh hay công cụ | `<thư mục dữ liệu>/config.json` (quyền 0600). Khóa không bao giờ nằm trong `.env`, `service.env` hay biến môi trường |
| Bản băm khóa của agent | `<thư mục dữ liệu>/api_keys.json`, quyền 0600 |

- Thư mục dữ liệu là ổ Docker `mcp-gdrive-rag-data` với bản Docker, `~/.local/share/mcp-gdrive-rag` với cách chạy thứ hai. Đó là thứ chính cần sao lưu; giữ bản sao lưu kín như chính thư mục này.
- Khóa của agent nằm ở phía agent (ví dụ `~/.claude.json`, `~/.codex/mcp-gdrive-rag.env`), không bao giờ trong thư mục thiết lập của dịch vụ.
- Thư mục `secrets` chỉ nên chứa những tệp dịch vụ này cần (tệp quyền Google, tệp khóa tìm theo ý nghĩa). Đừng để ở đó khóa hay mật khẩu của việc khác.
- Dịch vụ không đưa khóa và mã đăng nhập vào câu trả lời của công cụ, vào `status` hay vào nhật ký; riêng khóa của agent còn có bộ lọc nhật ký (mục Khóa của agent) làm lớp thứ hai. Ngoại lệ duy nhất: `key create` in khóa mới một lần.
- Nguồn `local:` không bao giờ đọc thư mục dữ liệu, thư mục `secrets` và `$CREDENTIALS_DIRECTORY`, và từ chối tệp trông giống khóa bí mật. Thư mục gốc `GDRAG_LOCAL_ROOT` bị từ chối khi nó là `/`, thư mục nhà, hoặc chứa hay nằm trong các thư mục riêng của dịch vụ (chương trình, thiết lập, dữ liệu, `state`, nhật ký, bộ nhớ đệm, tệp lúc chạy, `secrets`); chi tiết trong [docs/configuration.md](docs/configuration.md#thư-mục-và-công-cụ-quản-trị).
- Dịch vụ không hứa cô lập. Cách chạy thứ hai chạy bằng tài khoản của bạn, nên đọc được mọi thứ tài khoản đó đọc được; việc kiểm tra thư mục gốc chỉ giới hạn những gì vào chỉ mục, không phải một hàng rào. Bản Docker chạy bằng người dùng số 10001, không phải `root`; khi thử, mọi tiến trình trong container đều là người dùng đó và không có capability hiệu lực. Nó đọc được các tệp trong ảnh container và các thư mục gắn vào: `/data`, `/cache`, `/run/secrets` và `/local` (chỉ đọc). Hệ thống tệp gốc của container ghi được, và `compose.yaml` không đặt `cap_drop` hay `no-new-privileges`, nên container dùng thiết lập mặc định của Docker cho các phần đó (khi thử: `NoNewPrivs` là 0, seccomp bật).
- Đừng đưa `.env` lên GitHub.
- Xóa quyền Google trong dịch vụ không thu hồi quyền ở phía Google. Muốn thu hồi hẳn: gỡ ứng dụng tại <https://myaccount.google.com/permissions> (đăng nhập Gmail), hoặc xóa khóa của tài khoản dịch vụ trong Google Cloud.
