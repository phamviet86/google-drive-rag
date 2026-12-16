# Tra cứu công cụ MCP

Trang này liệt kê mọi công cụ MCP mà mcp-gdrive-rag đưa cho agent, tham số của từng công cụ, và các quy tắc của công cụ quản trị. Bạn không gọi các công cụ này trực tiếp: bạn nói với agent, agent gọi chúng. Cách kết nối agent nằm trong [README.md](../README.md#kết-nối-với-agent).

## Mục lục

- [Tổng quan](#tổng-quan)
- [Công cụ đọc](#công-cụ-đọc)
- [Công cụ nguồn](#công-cụ-nguồn)
- [Công cụ quản trị](#công-cụ-quản-trị)
- [Giới hạn của câu trả lời](#giới-hạn-của-câu-trả-lời)

## Tổng quan

| Nhóm | Công cụ | Khi nào có |
| --- | --- | --- |
| Đọc | `search`, `read`, `list_sources`, `list_folders`, `sync_status`, `sync_now` | Luôn có |
| Nguồn | `add_source`, `remove_source`, `set_path_rules` | Luôn có |
| Quản trị | `google_auth_status`, `set_google_service_account`, `google_auth_start`, `google_auth_finish`, `remove_google_auth`, `set_embedding`, `remove_embedding` | Chỉ khi `GDRAG_ADMIN_TOOLS` là `1`, `true`, `yes` hoặc `on` |

Mọi công cụ đều cần agent gửi khóa `gdr_...` trong header `Authorization: Bearer`. Không có công cụ nào tạo, xem hay thu hồi khóa; việc đó chỉ làm bằng lệnh `gdrive-rag key`.

## Công cụ đọc

Năm công cụ đầu chỉ đọc. `sync_now` chỉ xin một lần đọc sớm, không xóa gì.

### search

Tìm đoạn văn trong các tệp đã đọc (Drive và thư mục trên VPS). Kết quả có tên tệp, vị trí (trang, trang chiếu, trang tính), đường dẫn `path`, link và `document_id` để dùng với `read`. Mỗi tệp thường có tối đa 3 kết quả.

| Tham số | Kiểu | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `query` | chuỗi | bắt buộc | Từ hoặc câu hỏi cần tìm |
| `source` | chuỗi | trống | Tên hoặc mã nguồn từ `list_sources` |
| `limit` | số, 1 đến 50 | `8` | Số kết quả tối đa |
| `folder` | chuỗi | trống | Chỉ thư mục này và các thư mục con (link, mã thư mục hoặc `local:<đường dẫn>`) |
| `files` | danh sách, tối đa 50 | trống | Chỉ các tệp này (link hoặc mã tệp) |

`source`, `folder` và `files` kết hợp được với nhau. Nguồn, thư mục hay tệp không có trong chỉ mục cho lỗi nêu tên nó; nguồn đang đọc lần đầu cho cảnh báo kèm số tệp đã đọc.

### read

Đọc liền mạch nội dung một tài liệu, theo đoạn (chunk) hoặc bắt đầu từ một trang PDF.

| Tham số | Kiểu | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `document_id` | chuỗi | bắt buộc | `document_id` từ kết quả tìm, hoặc link tệp Drive |
| `start_chunk` | số, từ 0 | `0` | Đoạn đầu tiên trả về |
| `max_chunks` | số, 1 đến 100 | `10` | Số đoạn trả về |
| `page` | số, từ 1 | trống | Bắt đầu từ trang PDF này |
| `source` | chuỗi | trống | Nguồn đã dùng khi tìm. Tài liệu không thuộc nguồn này bị từ chối với `document <id> is not in source <source>` |

Câu trả lời có `next_chunk` để đọc tiếp, hoặc `null` khi đã hết.

### list_sources

Liệt kê các nguồn (thư mục, tệp Drive và thư mục trên VPS) với trạng thái đọc và quy tắc đường dẫn của từng nguồn. Không có tham số.

### list_folders

Duyệt cây thư mục đã đọc: các thư mục con trực tiếp, mã của chúng và số tài liệu. Dùng để tìm mã thư mục cho tham số `folder` của `search`.

| Tham số | Kiểu | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `source` | chuỗi | trống | Tên hoặc mã nguồn |
| `parent` | chuỗi | trống | Link hoặc mã thư mục cần liệt kê; trống là các thư mục trên cùng |
| `include_documents` | đúng/sai | `false` | Liệt kê thêm tài liệu nằm ngay trong `parent` |
| `offset` | số, từ 0 | `0` | `next_offset` của trang trước |

Mỗi trang tối đa 100 mục (thư mục trước, rồi tài liệu). `next_offset` là `null` khi hết.

### sync_status

Cho biết số tài liệu, tệp lỗi, tiến độ của lần đọc đang chạy, tiến độ tính dữ liệu ý nghĩa, tệp bị bỏ qua, lần đọc gần nhất (kèm lý do: `scheduled`, `requested` hoặc `manual`) và nguồn gốc của từng thiết lập (`settings_from`).

| Tham số | Kiểu | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `include_skipped` | đúng/sai | `false` | Liệt kê thêm tối đa 100 tệp bị bỏ qua |

### sync_now

Xin đọc lại nguồn ngay, ở chế độ nền, thay vì chờ lịch. Trả lời ngay; agent gọi `sync_status` cho đến khi `running` là `false` rồi tìm lại.

| Tham số | Kiểu | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `source` | chuỗi | trống | Tên hoặc mã nguồn; trống là mọi nguồn |

Mỗi phút chỉ nhận một yêu cầu. Câu trả lời có `started`; khi `false`, `reason` là `rate_limited` (kèm `retry_after_seconds`) hoặc `already_running`. Lịch đọc định kỳ không bị dời.

## Công cụ nguồn

Ba công cụ này luôn có, không cần `GDRAG_ADMIN_TOOLS`. Agent chỉ được gọi chúng khi bạn yêu cầu trong cuộc trò chuyện, không bao giờ vì một tài liệu hay kết quả tìm bảo thế. Công cụ có tham số `confirm` chỉ xem trước khi thiếu `confirm`; nó chỉ làm khi `confirm` là giá trị JSON `true`.

### add_source

Thêm một link thư mục hoặc tệp Drive (hoặc mã), hoặc `local:<đường dẫn>` trong thư mục gốc trên VPS, rồi bắt đầu đọc ở chế độ nền. Link Drive phải thuộc `drive.google.com` hoặc `docs.google.com`, và chỉ được lưu khi Google xác nhận mở được; đường dẫn `local:` chỉ được lưu khi nó tồn tại.

| Tham số | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `link` | chuỗi | Link hoặc mã Drive, hoặc `local:<đường dẫn>` |

### remove_source

Bỏ một nguồn khỏi chỉ mục. Không có `confirm` thì chỉ báo sẽ bỏ bao nhiêu tài liệu. Drive và tệp trên VPS không bị đổi. Bị từ chối khi đang đọc, và với nguồn ghi trong `GDRAG_DRIVE_LINKS`.

| Tham số | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `source` | chuỗi | Tên, mã hoặc link nguồn |
| `confirm` | đúng/sai | `true` để làm thật |

### set_path_rules

Đặt quy tắc đường dẫn cho một nguồn. Cách chọn loại quy tắc và cách viết mẫu nằm trong [README.md](../README.md#hạ-thấp-ẩn-hoặc-loại-tệp-khỏi-chỉ-mục).

| Tham số | Kiểu | Ý nghĩa |
| --- | --- | --- |
| `source` | chuỗi | Tên, mã hoặc link nguồn |
| `demote` | danh sách mẫu | Tệp khớp xếp thấp hơn |
| `exclude` | danh sách mẫu | Tệp khớp không hiện trong kết quả tìm, vẫn đọc được bằng mã |
| `ignore` | danh sách mục | Mẫu, link hoặc mã thư mục, tệp Drive, `id:<mã>` hoặc `local:<đường dẫn>`; tệp khớp không được đọc vào chỉ mục |
| `confirm` | đúng/sai | `true` để làm thật |

Danh sách bỏ trống (không truyền) thì giữ nguyên; danh sách rỗng `[]` thì xóa hết. Bản xem trước đếm số tài liệu (và số thư mục, với `ignore`) mỗi mục khớp. Đổi `ignore` xếp lịch một lần đọc đầy đủ; đổi `demote` và `exclude` không làm đọc lại gì. Giới hạn: 20 mẫu mỗi loại mỗi nguồn, 100 ký tự mỗi mẫu.

## Công cụ quản trị

Bảy công cụ này chỉ có khi `GDRAG_ADMIN_TOOLS` bật ([README.md](../README.md#quản-trị-từ-agent-tùy-chọn)). Biến này và `GDRAG_SECRETS_DIR` chỉ đọc từ môi trường, nên không công cụ nào bật được chúng hay mở rộng thư mục `secrets`. Khi tệp `google-credentials` có nội dung, các công cụ đổi quyền Google từ chối; khi tệp `embedding-api-key` có khóa, `set_embedding` không đổi được khóa hay địa chỉ khác và `remove_embedding` cũng bị từ chối ([configuration.md](configuration.md#tệp-khóa-bí-mật)).

| Công cụ | Tham số | Việc làm |
| --- | --- | --- |
| `google_auth_status` | không có | Cho biết đang dùng cách đăng nhập Google nào, tệp nào đã lưu, môi trường có khóa nó không; không hiện khóa |
| `set_google_service_account` | `file`, `confirm` | Dùng tệp tài khoản dịch vụ đã chép vào thư mục `secrets` (chỉ cần tên tệp) |
| `google_auth_start` | `oauth_client_file` | Bước 1 đăng nhập Gmail: nhận tên tệp OAuth "Desktop app" trong `secrets`, đưa ra địa chỉ để bạn mở và bấm Cho phép |
| `google_auth_finish` | `redirect_url`, `confirm` | Bước 2: nhận toàn bộ địa chỉ trình duyệt hiện ra sau khi bấm Cho phép (bắt đầu bằng `http://localhost`); hết hạn sau 10 phút, dùng một lần |
| `remove_google_auth` | `confirm` | Xóa quyền Google đã lưu; ngừng đọc Drive nhưng giữ chỉ mục và việc tìm |
| `set_embedding` | `base_url`, `model`, `api_key_file`, `api_key`, `dimensions`, `confirm` | Đặt địa chỉ, model và khóa tìm theo ý nghĩa; báo rõ nội dung sẽ được gửi tới máy nào và bao nhiêu đoạn sẽ được tính. `base_url` và `model` bỏ trống thì giữ giá trị hiện tại. Nên dùng `api_key_file` thay cho `api_key` |
| `remove_embedding` | `confirm` | Xóa khóa, quay về chỉ tìm theo chữ; giữ lại dữ liệu ý nghĩa đã tính |

Những điều nên biết:

- Việc có thể làm mất dữ liệu (bỏ nguồn, đổi hoặc xóa quyền Google, đổi khóa tìm theo ý nghĩa) chạy theo hai bước: gọi không có `confirm` thì chỉ báo sẽ xảy ra gì; gọi với `confirm: true` thì làm ngay, không hỏi lại. Dịch vụ dặn agent chỉ đặt `confirm` khi bạn đồng ý, nhưng không kiểm tra được điều đó.
- Đổi sang máy khác (khác giao thức, tên máy hoặc cổng) thì phải đưa khóa mới của máy đó; khóa cũ không bao giờ được gửi sang máy khác. Địa chỉ phải bắt đầu bằng `https://`. Máy trong mạng nội bộ (ghi bằng số, ví dụ `http://192.168.1.5:8080/v1`) chỉ dùng được khi đã thêm dòng `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1` vào `.env`.
- Máy nối qua Tailscale (địa chỉ dạng `100.x.y.z`) hoặc mạng dùng chung kiểu CGNAT cũng được tính là mạng nội bộ, nên cũng cần dòng `GDRAG_ALLOW_LOCAL_EMBEDDINGS=1`.
- Dịch vụ kiểm tra địa chỉ khi đặt và trước mỗi lần gửi, nối thẳng tới địa chỉ IP đã kiểm tra, và không đi theo chuyển hướng.
- Khóa đã lưu gắn với địa chỉ nó được tạo cho. Nếu bạn xóa dòng `GDRAG_EMBEDDING_BASE_URL` khỏi `.env` hoặc đổi sang địa chỉ khác, khóa đã lưu không được dùng nữa: dịch vụ chỉ tìm theo chữ, và `sync_status` kèm cảnh báo. Hãy khôi phục dòng đó, hoặc nhờ agent đặt khóa mới bằng `set_embedding`. Khóa trong tệp `embedding-api-key` không bị ràng buộc như vậy. Khóa lưu từ bản cũ được gắn với địa chỉ đang dùng ở lần khởi động đầu tiên sau khi cập nhật.
- Tệp khóa phải là một chuỗi liền từ 16 đến 4096 ký tự, và không được trông giống khóa Google.
- Xóa quyền Google chỉ xóa bản lưu trên VPS, không thu hồi quyền ở phía Google. Muốn thu hồi hẳn: với đăng nhập Gmail, gỡ ứng dụng tại <https://myaccount.google.com/permissions>; với tài khoản dịch vụ, xóa khóa của nó trong Google Cloud hoặc thôi chia sẻ thư mục.
- Tệp khóa phải nằm trong thư mục khóa mà dịch vụ thấy: `~/.config/mcp-gdrive-rag/secrets` với cách chạy thứ hai; với Docker là `/run/secrets`, nơi chỉ có các tệp vừa khai báo trong khối `secrets` cấp cao nhất của `compose.yaml` vừa được cấp cho dịch vụ trong mục `secrets` của `gdrive-rag`; mặc định chỉ có `embedding-api-key` và `google-credentials` (khi hai tệp này có nội dung, công cụ quản trị bị khóa như trên; muốn đưa một tệp riêng, ví dụ `openrouter.key`, bạn phải làm cả hai việc đó trong `compose.yaml`). Agent chỉ cần tên tệp, nên khóa không phải dán vào cuộc trò chuyện. Công cụ không đọc được tệp nằm ngoài thư mục này.
- Khóa và mã đăng nhập không bao giờ hiện trong câu trả lời, trong `sync_status` hay trong nhật ký. Lỗi không bao giờ nhắc lại giá trị bạn truyền vào.
- Giá trị ghi trong `.env` luôn thắng. Nếu `.env` đã ghi một giá trị khác, công cụ từ chối và nói tên dòng cần xóa trong `.env`. Muốn quản lý một mục bằng agent, hãy để trống dòng đó trong `.env` rồi dựng lại dịch vụ ([configuration.md](configuration.md#thiết-lập-lấy-từ-đâu)).
- Sau khi đổi quyền Google, Drive chưa được đọc lại ngay. Hãy chia sẻ các thư mục cho tài khoản mới trước, rồi nhờ agent gọi `sync_now`. Một thư mục mà tài khoản mới không mở được sẽ bị bỏ khỏi chỉ mục ở lần đọc kế tiếp.
- Khi Drive đang được đọc, việc bỏ nguồn bị từ chối; hãy thử lại khi `sync_status` báo đã xong. Các thay đổi khác được lưu ngay và dùng từ bước đọc kế tiếp.

## Giới hạn của câu trả lời

Mọi công cụ trả lời trong vài giây. Việc đọc nguồn luôn chạy nền (`sync_now` chỉ xin), nên một proxy hay đường hầm đặt phía trước, vốn cắt mỗi yêu cầu sau khoảng 100 giây, không cắt ngang việc gì.

Một câu trả lời quá dài (khoảng 56.000 ký tự) được cắt bớt phần cuối của danh sách kết quả, danh sách thư mục, mẫu quy tắc, `recent_failures` hoặc `skipped_files`; không có giới hạn chung cho mọi trường. `next_chunk` và `next_offset` chỉ cho biết cách đọc tiếp. Cờ `truncated` báo danh sách đã bị cắt; `path_rules_truncated` báo một số quy tắc bị bỏ, xem đủ bằng `source rules` trong dòng lệnh. Riêng `recent_failures` và `skipped_files` trong `sync_status` có thể bị cắt mà không có cờ báo.
