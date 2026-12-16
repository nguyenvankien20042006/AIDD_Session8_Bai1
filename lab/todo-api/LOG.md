# Nhật ký: từ ý tưởng đến plan cho tính năng tìm kiếm và lọc

Mức AI: AI-2 khi làm việc với agent (hỏi đáp, lập plan); AI-0 khi duyệt spec và plan (bài thực hành môn AI-Driven Development).

- Họ tên: Nguyễn Văn Kiên
- Lớp: AI-Driven Development
- Bản Antigravity (ghi như IDE hiển thị ở mục thông tin phiên bản; không thấy thì ghi "không thấy"): không thấy (Antigravity IDE, mô hình Gemini 4 Hydrogen High)
- Preset quyền đang dùng (Request Review, Auto hoặc Turbo): Request Review
- Ngày làm: 16/12/2026

## 1. Nhật ký brainstorm

Mỗi lượt agent nhắn một dòng. Cột 2 chép nguyên văn câu hỏi của agent (câu có dấu hỏi) hoặc tóm tắt điều agent đề xuất, trình bày lại. Cột 3 ghi một trong năm loại: Câu mở, Lựa chọn, Cách làm, Trình bày lại, Khác (lời của agent không thuộc bốn loại đầu, ví dụ báo đã ghi spec). Cột 4 chép câu các bạn đã gửi. Cột 5 ghi một trong bốn nguồn: Lời chị Linh, Lời Hà (chép từ `requester-notes.md`), Mình quyết (kèm lý do ngắn), Đồng ý đề xuất.

| Lượt | Agent hỏi hoặc đề xuất | Loại | Mình trả lời | Nguồn câu trả lời |
|---|---|---|---|---|
| 1 | Đọc `AGENTS.md`, `src/routes/tasks.js`, `src/utils/input.js`, `src/utils/date.js`, `docs/api.md`, `data/tasks.json`. Hỏi: "Chị Linh và Hà cần tìm kiếm và lọc danh sách việc để phục vụ màn hình nào trên app, và phạm vi tìm kiếm chỉ trong tên việc hay cả người phụ trách?" | Câu mở | "Hà: App sắp có màn hình \"Việc của nhóm\" với một ô tìm việc và mấy nút lọc. Chị Linh: Ô tìm chỉ tìm trong tên việc thôi. Tìm theo tên người phụ trách thì để lần sau." | Lời Hà |
| 2 | Đề xuất: tìm tên việc kiểu khớp một phần, không phân biệt hoa thường, hỗ trợ gõ không dấu và bỏ khoảng trắng thừa. Hỏi: "Khi người dùng xóa hết chữ trong ô tìm và app gửi tham số tìm rỗng, mình nên trả toàn bộ danh sách hay báo lỗi 400?" | Lựa chọn | "Hà: Ô tìm là tìm theo tên việc, gõ một phần tên là phải ra. Người dùng gõ trên điện thoại nên hay gõ không dấu (\"dang nhap\"), có lúc để Caps Lock, có lúc thừa dấu cách ở đầu, ở cuối hay giữa hai chữ. Khi người dùng xóa hết chữ trong ô tìm, app vẫn gửi tham số tìm với giá trị rỗng. Lúc đó hiện cả danh sách như chưa tìm." | Lời Hà |
| 3 | Hỏi: "App cần lọc theo những tiêu chí nào khác ngoài `done`, và với việc chưa đặt hạn (`due_date: null`) thì khi lọc theo khoảng ngày có tính vào kết quả không?" | Lựa chọn | "Hà: Nút lọc gồm: theo người phụ trách (app có sẵn số của từng thành viên), xong hay chưa xong (cái này API đã có rồi), và theo hạn \"từ ngày ... đến ngày ...\". Chị Linh: Sáng thứ Hai chị họp nhóm, chị cần xem việc của từng người có hạn trong tuần đó. Việc chưa đặt hạn thì không tính là việc có hạn trong tuần." | Lời chị Linh |
| 4 | Đề xuất: bật nhiều bộ lọc dùng logic AND; không tìm thấy việc trả HTTP 200 `[]`; giữ dạng phản hồi mảng việc như hiện tại. Hỏi: "Khi người dùng hoặc app gửi tham số lạ (gõ nhầm tên tham số) hoặc giá trị sai định dạng thì server bỏ qua hay báo lỗi 400?" | Lựa chọn | "Hà: Người dùng hay bật nhiều nút cùng lúc, kết quả phải thỏa hết các nút đang bật. Không tìm thấy gì thì trả mảng rỗng. App rẽ nhánh theo mã lỗi như bây giờ (`done=maybe` đang trả 400 `INVALID_QUERY`). Gửi tham số mà server không hiểu thì báo lỗi giúp mình. Phản hồi giữ nguyên dạng như `GET /tasks` hiện nay." | Lời Hà |
| 5 | Đưa 2 cách đặt tên tham số trên `GET /tasks`: Cách 1 dùng `q`, `done`, `assignee_id`, `due_from`, `due_to` (theo `snake_case` trong `AGENTS.md`, tận dụng `parseId` và `isValidDate`); Cách 2 dùng `search`, `status`, `member`, `from`, `to`. Đề xuất Cách 1. Hỏi: "Bạn chọn cách nào, và có cần sắp xếp hay chia trang không?" | Cách làm | "Cách 1 (dùng `q`, `done`, `assignee_id`, `due_from`, `due_to`, vì ngắn gọn, đúng quy ước `snake_case` của `AGENTS.md` và giữ tương thích tham số `done`). Chị Linh: Lần này chưa cần sắp xếp hay chia trang. Thứ tự cứ như danh sách hiện nay." | Mình quyết (giữ tương thích `done` và `snake_case`) |
| 6 | Trình bày lại thiết kế: User story, 5 tham số query (`q`, `done`, `assignee_id`, `due_from`, `due_to`), quy tắc chuẩn hóa chuỗi tìm (bỏ dấu, thường, gộp khoảng trắng), kiểm tra hợp lệ trả 400 `INVALID_QUERY` (tham số lạ, `done` sai, `assignee_id` không nguyên dương, `due_from`/`due_to` sai ngày `YYYY-MM-DD` hoặc `due_from > due_to`), và mục Ngoài phạm vi. Hỏi: "Điều gì sai hoặc còn thiếu?" | Trình bày lại | "Đúng rồi. Ghi spec vào `docs/specs/task-search-filter.md`, chưa sửa tệp khác và chưa lập plan." | Đồng ý đề xuất |
| 7 | Báo đã ghi spec vào `docs/specs/task-search-filter.md`, chưa sửa mã nguồn, chưa commit và chưa lập plan. | Khác | "(Chưa trả lời duyệt ngay; kiểm tra `LOG.md` và commit bước Brainstorm trước)" | Mình quyết (tuân thủ quy trình từng bước) |

## 2. Quyết định đã chốt

- Màn hình "Việc của nhóm" trên app cần tìm kiếm theo tên việc và lọc theo người phụ trách, trạng thái hoàn thành, khoảng hạn (lời Hà).
- Tìm theo tên việc (`q`): khớp một phần tên, không phân biệt chữ hoa/thường, hỗ trợ gõ không dấu tiếng Việt, bỏ khoảng trắng thừa ở đầu, cuối và giữa các từ; không tìm theo tên người phụ trách trong đợt này (lời Hà, lời chị Linh).
- Khi `q` rỗng (`q=`): trả về toàn bộ danh sách (như không tìm) (lời Hà).
- Bộ lọc kết hợp bằng logic AND trên 5 tham số `q`, `done`, `assignee_id`, `due_from`, `due_to` (lời Hà kết hợp mình quyết đặt tên tham số theo `snake_case` của `AGENTS.md`).
- Khi lọc theo hạn (`due_from` và/hoặc `due_to`), các việc có `due_date: null` bị loại khỏi kết quả (lời chị Linh).
- Không có việc khớp trả HTTP 200 với mảng rỗng `[]`; giữ nguyên cấu trúc JSON mảng việc và thứ tự danh sách hiện có, chưa sắp xếp hay chia trang (lời Hà, lời chị Linh).
- Tham số không hỗ trợ (tham số lạ) hoặc giá trị lọc sai định dạng (`done` không phải `true`/`false`, `assignee_id` không phải số nguyên dương, `due_from`/`due_to` không phải ngày `YYYY-MM-DD` hợp lệ, hoặc `due_from > due_to`) đều trả HTTP 400 với mã lỗi `INVALID_QUERY` (lời Hà, đề xuất của agent mình đồng ý).
- Cập nhật bảng `docs/api.md` khi triển khai (giai đoạn code sau buổi này) để app gọi đúng tên tham số (lời Hà, `AGENTS.md`).

## 3. Duyệt spec

- Tên tệp spec: `docs/specs/task-search-filter.md`
- `node check.mjs spec <tệp spec>` lần đầu (bản agent viết): Kết quả: 7/7 mục đạt (22 tiêu chí, đủ 7/7 loại trường hợp biên).
- Điều đã sửa khi duyệt (nhờ agent sửa hay tự sửa tay, sửa gì): Tự sửa tay khi đối chiếu lại `requester-notes.md` và `data/tasks.json`: kiểm tra kỹ từng ID việc (`#1`..`#6`), bổ sung rõ quy tắc `due_date: null` bị loại ở tiêu chí 10–12, tách riêng tiêu chí giữ `GET /tasks` mặc định và `npm run check` (tiêu chí 21–22), ghi rõ ngoài phạm vi không tìm theo tên người phụ trách.
- `node check.mjs spec <tệp spec>` sau khi sửa: Kết quả: 7/7 mục đạt (22 tiêu chí, 7/7 loại trường hợp biên).

## 4. Lập plan

- Tên tệp plan: `docs/plans/task-search-filter.md`
- `node check.mjs plan <tệp plan>`: Kết quả: 7/7 mục đạt (4 task, độ phủ 20/20 tiêu chí của spec).
- Điều thấy khi đọc plan (task nào to, task nào thiếu lệnh kiểm, đã xử lý thế nào): Đã đối chiếu cả 4 task: không task nào gộp cả tính năng; Task 2 tách riêng `src/utils/task-query.js` (tên thường nối gạch ngang theo `AGENTS.md`) trước khi nối vào `handleListTasks` ở Task 3; mỗi task đều có `Run:` và `Expected:` cụ thể, không có câu kiểm mơ hồ; tuân thủ dừng đọc diff ở cuối mỗi task và chưa viết code.

## 5. Số liệu

| Phần | Lượt gửi cho agent | Lần từ chối xin quyền | Agent có sửa src/ hay test/ không |
|---|---|---|---|
| Brainstorm | 6 | 0 | Không |
| Plan | 1 | 0 | Không |
