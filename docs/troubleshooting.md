# Xử lý sự cố

Tìm hiện tượng bạn gặp, đọc nguyên nhân, rồi làm theo cách xử lý. Các lệnh dưới đây viết cho bản Docker và chạy trong `~/mcp-gdrive-rag`; với cách chạy thứ hai, đổi `sudo docker compose exec gdrive-rag gdrive-rag` thành lệnh tắt `gdrive-rag` (bước 10 của cách đó trong [README.md](../README.md#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker)).

## Mục lục

- [Cài đặt và khởi động](#cài-đặt-và-khởi-động)
- [Quyền Google và nguồn](#quyền-google-và-nguồn)
- [Đọc tài liệu](#đọc-tài-liệu)
- [Agent không kết nối được](#agent-không-kết-nối-được)
- [Tìm theo ý nghĩa](#tìm-theo-ý-nghĩa)

## Cài đặt và khởi động

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `docker compose up` báo `port is already allocated` | Bản chạy thẳng bằng systemd, hoặc một chương trình khác, đang giữ cổng 8765 | Bản systemd: `systemctl --user disable --now mcp-gdrive-rag`. Chỉ chạy một trong hai cách |
| `systemctl --user status mcp-gdrive-rag` báo lỗi khi khởi động | Chưa tạo `~/.mcp-gdrive-rag/.venv`, hoặc thiếu thư mục ở bước 3 của cách chạy thứ hai | Xem `journalctl --user -u mcp-gdrive-rag -n 100`; làm lại bước 3 và 4 của cách chạy thứ hai, rồi `systemctl --user restart mcp-gdrive-rag` |
| Dịch vụ systemd dừng khi bạn thoát SSH | Chưa bật linger cho tài khoản | Chạy một lần `sudo loginctl enable-linger "$USER"` |
| `python -m gdrive_rag.ocr` báo `OCR self-test failed` | Thiếu `tesseract` hoặc dữ liệu tiếng Việt, tiếng Anh | Cài lại các gói ở bước 2 của "Cách chạy thứ hai" trong [README.md](../README.md#cách-chạy-thứ-hai-chạy-thẳng-trên-vps-không-dùng-docker) |

## Quyền Google và nguồn

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| Nguồn báo `not found or not shared` | Thư mục chưa chia sẻ cho email tài khoản dịch vụ, hoặc link sai | Chia sẻ thư mục với quyền Người xem, rồi chạy `sudo docker compose exec gdrive-rag gdrive-rag sync` |
| Báo `Google sign-in expired` | Đăng nhập Gmail hết hạn sau 7 ngày (ứng dụng ở chế độ Testing) | Chạy `sudo docker compose exec gdrive-rag gdrive-rag auth google`, hoặc chuyển sang tài khoản dịch vụ |
| `setup`, `auth remove` hoặc `auth google --service-account` báo `Google access is set by ... outside the app (.env or the secrets folder)` | Tệp `secrets/google-credentials` có nội dung, hoặc `.env` ghi `GDRAG_GOOGLE_AUTH`; hai chỗ này luôn thắng | Đổi tệp `google-credentials` (hoặc làm trống nó), xóa dòng `GDRAG_GOOGLE_AUTH` khỏi `.env`, chạy `sudo docker compose up -d`, rồi chạy lại lệnh |
| Nhật ký báo `the google-credentials secret file cannot be read by this user` | Tệp chưa giao cho dịch vụ | Chạy `sudo chown -R 10001:10001 secrets && sudo chmod 600 secrets/*` (bước 4 của cách Docker), rồi `sudo docker compose up -d` |
| `docker compose up` báo `bind source path does not exist` | Thiếu tệp `secrets/embedding-api-key` hoặc `secrets/google-credentials` | Tạo tệp còn thiếu (để trống cũng được) như bước 4 của cách Docker |
| Nhật ký báo `GDRAG_EMBEDDING_API_KEY is no longer read` hoặc `GDRAG_GOOGLE_CREDENTIALS is no longer read` | `.env` còn dòng của bản 0.7.1 trở xuống; khóa bí mật giờ chỉ đọc từ tệp | Chuyển giá trị vào tệp trong `secrets` ([Cập nhật lên bản mới](../README.md#cập-nhật-lên-bản-mới)), xóa dòng đó, rồi `sudo docker compose up -d` |
| `source add` không lưu nguồn | Google chưa xác nhận bạn mở được link đó | Kiểm tra link và việc chia sẻ, rồi thêm lại |
| Bỏ nguồn bị từ chối | Drive đang được đọc, hoặc nguồn ghi trong `GDRAG_DRIVE_LINKS` | Thử lại khi `status` báo đã đọc xong; với `GDRAG_DRIVE_LINKS`, xóa link đó khỏi `.env` rồi `sudo docker compose up -d` trước |
| `status` báo `local_folder` có `error` | Thư mục gốc trên VPS trống, chưa gắn (ổ đĩa chưa cắm) hoặc không đọc được | Cắm lại ổ đĩa hoặc sửa quyền (`sudo chmod -R a+rX <thư mục>`); dịch vụ không xóa gì trong lúc lỗi |

## Đọc tài liệu

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `status` báo tệp lỗi | Tệp hỏng, có mật khẩu hoặc quá 200 MB | Mở tệp trên Drive để kiểm tra; các tệp khác không bị ảnh hưởng. Tệp lỗi được thử lại sau 24 giờ hoặc khi tệp đổi |
| Tệp lỗi có thông báo bắt đầu bằng `download:` | Không tải được tệp đó từ Drive | Dịch vụ thử lại ở mỗi lần đọc; kiểm tra quyền của tệp trên Drive |
| `ocr_unavailable` lớn hơn 0 | Thiếu chương trình Tesseract hoặc dữ liệu của một ngôn ngữ trong `GDRAG_OCR_LANGS`, nên trang scan chưa có chữ | Kiểm tra mục "Đọc bản scan bằng ngôn ngữ khác" trong [README.md](../README.md#đọc-bản-scan-bằng-ngôn-ngữ-khác), rồi dựng lại container bằng `sudo docker compose up -d --build`. Tệp sẽ được đọc lại khi OCR chạy được |
| `skipped` lớn hơn 0 | Loại tệp dịch vụ chưa đọc được (`.rar`, `.zip`, lối tắt Drive), hoặc tệp bị quy tắc `ignore` loại | Xem danh sách bằng `status --skipped`; các tệp này không lỗi |
| Kết quả tìm còn thiếu, kèm lời nhắc `is still on its first sync` | Nguồn đang được đọc lần đầu | Hỏi lại khi `status` báo đã đọc xong |

## Agent không kết nối được

Thử nhanh trên VPS, thay `<khóa>` bằng khóa của agent:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST http://127.0.0.1:8765/mcp -H "Authorization: Bearer <khóa>"
```

Mã khác `401`, `421`, `429` nghĩa là khóa đã được nhận (thường là `400` hoặc `406`, vì lệnh thử không gửi nội dung MCP).

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| Agent không thấy công cụ | Dịch vụ chưa chạy, agent chưa đăng ký dịch vụ, hoặc agent chạy trên máy khác mà chưa mở đường hầm SSH | Chạy `sudo docker compose ps` và `curl http://127.0.0.1:8765/healthz` trên máy chạy agent (phải thấy `{"ok":true}`), rồi làm lại "Kết nối với agent" trong [README.md](../README.md#kết-nối-với-agent) |
| `401` | Agent không gửi khóa, khóa gõ sai, hoặc khóa đã bị thu hồi. Chưa tạo khóa nào thì mọi lần gọi đều bị `401` | Chạy `key list` xem khóa còn không; tạo khóa mới và đưa lại cho agent. Với Codex, mở Codex từ một cửa sổ dòng lệnh mới |
| Claude Code hoặc MCP Inspector báo `Dynamic Client Registration rejected (HTTP 404): ... this server has no OAuth: send the header Authorization: Bearer <key> ...` | Agent được thêm mà không có header `Authorization`, nên nó thử đăng nhập kiểu OAuth. Dịch vụ không dùng OAuth, chỉ dùng khóa | Tạo khóa bằng `key create --name <tên>`, xóa agent đó rồi thêm lại kèm `--header "Authorization: Bearer <khóa>"` (xem "Kết nối với agent" trong [README.md](../README.md#kết-nối-với-agent)) |
| `405` khi mở `/mcp` bằng trình duyệt hoặc lệnh `GET` | `/mcp` chỉ nhận `POST`; dịch vụ không mở luồng `GET` | Không cần sửa. Agent vẫn chạy bình thường; để thử dịch vụ, dùng lệnh `curl` ở đầu mục này |
| `400` khi có `?key=` (hoặc `token`, `api_key`, `access_token`) trong địa chỉ | Khóa bị đặt vào địa chỉ | Xóa phần đó khỏi địa chỉ, gửi khóa bằng header `Authorization`, và thu hồi khóa đó vì nó có thể đã nằm trong nhật ký |
| `421` | Agent gọi bằng một tên máy (Host) mà dịch vụ không nhận, thường do đi qua tên miền hoặc proxy | Thêm đúng tên đó vào `GDRAG_ALLOWED_HOSTS` trong `.env`, rồi `sudo docker compose up -d` |
| `403` | Trình duyệt hoặc proxy gửi một nguồn gốc (Origin) không được phép | Thêm tên máy đó vào `GDRAG_ALLOWED_HOSTS`; mỗi mục cho phép cả `http://` và `https://` của nó |
| `429` | Thử khóa sai quá nhiều lần trong một phút: hơn 5 lần cho cùng một khóa, hoặc hơn 30 lần với khóa lạ | Chờ số giây ghi trong `Retry-After` (tối đa 5 phút), sửa khóa, rồi thử lại |
| `503` | Tệp giữ khóa `api_keys.json` trong thư mục dữ liệu bị hỏng hoặc không đọc được | Xem nhật ký (`sudo docker compose logs --tail 100 gdrive-rag`); xóa tệp đó rồi tạo lại khóa cho từng agent |
| `key create` báo `an active key is already named <tên>` | Đã có một khóa đang dùng cùng tên | Chọn tên khác, hoặc thu hồi khóa cũ trước bằng `key revoke <tên>` |
| `key revoke` báo `no active key matches that id or name` | Không có khóa đang dùng nào khớp | Xem tên và mã đúng bằng `key list` |

## Tìm theo ý nghĩa

| Hiện tượng | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `status` có `embeddings.warning`, và chỉ tìm theo chữ | Khóa đã lưu gắn với một địa chỉ khác địa chỉ đang dùng (ví dụ đã xóa `GDRAG_EMBEDDING_BASE_URL` khỏi `.env`) | Khôi phục địa chỉ cũ, hoặc ghi khóa của địa chỉ mới vào tệp `secrets/embedding-api-key` rồi khởi động lại dịch vụ |
| `embedding set` hoặc `set_embedding` từ chối địa chỉ | Địa chỉ không phải `https://` tới máy công khai, hoặc là máy trong mạng nội bộ, Tailscale hay CGNAT | Dùng `https://`; với máy nội bộ, thêm `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1` vào `.env` rồi `sudo docker compose up -d` |
| `embeddings.pending` lớn và không giảm, `last_error` có lỗi | Dịch vụ embedding từ chối hoặc không trả lời | Kiểm tra khóa và số dư tài khoản OpenRouter; đoạn văn bị từ chối riêng lẻ hiện ở `embeddings.rejected` |
| Vừa đổi địa chỉ, model hay số chiều thì chỉ tìm theo chữ | Dịch vụ đang tính lại toàn bộ dữ liệu ý nghĩa | Chờ `embeddings.pending` về 0 |
