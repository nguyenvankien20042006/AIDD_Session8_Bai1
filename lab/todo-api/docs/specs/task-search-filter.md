# Spec: tìm kiếm và lọc danh sách việc (GET /tasks)

Ngày: 16/12/2026 · Người viết: agent (sau buổi hỏi đáp) · Người duyệt: Nguyễn Văn Kiên · Trạng thái: đã duyệt
Yêu cầu gốc của chị Linh: "Hà cần tìm kiếm và lọc danh sách việc trên app. Thêm tìm kiếm và lọc cho GET /tasks."

## User story
Là người dùng màn hình "Việc của nhóm" trên app Todo (chị Linh và thành viên nhóm), mình muốn tìm kiếm việc theo tên và lọc theo người phụ trách, trạng thái hoàn thành, khoảng thời gian hạn, để nhanh chóng tìm đúng các việc cần theo dõi (như việc trong tuần cho buổi họp thứ Hai).

## Tiêu chí chấp nhận
Chạy ở thư mục repo, dữ liệu là `data/tasks.json` hiện có (việc `#1` đến `#6`). Mỗi tiêu chí: lệnh → mã HTTP → các việc trả về theo thứ tự danh sách gốc (hoặc mã lỗi).

1. Tìm một phần tên việc (có dấu): `node scripts/try-request.js GET "/tasks?q=đăng nhập"` → HTTP 200, việc `#1, #5`.
2. Tìm không phân biệt chữ hoa, chữ thường: `node scripts/try-request.js GET "/tasks?q=ĐĂNG NHẬP"` → HTTP 200, việc `#1, #5`.
3. Tìm khi gõ không dấu tiếng Việt (gồm cả `đ` thành `d`): `node scripts/try-request.js GET "/tasks?q=dang nhap"` → HTTP 200, việc `#1, #5`.
4. Tìm không dấu cho cụm từ khác: `node scripts/try-request.js GET "/tasks?q=bao cao tuan"` → HTTP 200, việc `#3`.
5. Tìm với khoảng trắng thừa ở đầu, cuối và giữa hai từ: `node scripts/try-request.js GET "/tasks?q=%20%20dang%20%20nhap%20"` → HTTP 200, việc `#1, #5`.
6. Tham số tìm rỗng (người dùng xóa hết chữ trong ô tìm): `node scripts/try-request.js GET "/tasks?q="` → HTTP 200, cả 6 việc `#1, #2, #3, #4, #5, #6`.
7. Tìm kiếm không có kết quả: `node scripts/try-request.js GET "/tasks?q=khongtontai"` → HTTP 200, `[]` (mảng rỗng).
8. Lọc theo người phụ trách (`assignee_id`): `node scripts/try-request.js GET "/tasks?assignee_id=3"` → HTTP 200, việc `#1, #5`.
9. Lọc theo người phụ trách chưa có việc nào: `node scripts/try-request.js GET "/tasks?assignee_id=99"` → HTTP 200, `[]` (mảng rỗng).
10. Lọc theo khoảng hạn `due_from` đến `due_to` (tính cả ngày biên; bỏ qua việc `due_date: null` là `#4`): `node scripts/try-request.js GET "/tasks?due_from=2026-12-10&due_to=2026-12-14"` → HTTP 200, việc `#2, #3, #5`.
11. Lọc chỉ với `due_from` (việc `due_date: null` là `#4` bị loại): `node scripts/try-request.js GET "/tasks?due_from=2026-12-14"` → HTTP 200, việc `#3, #6`.
12. Lọc chỉ với `due_to` (việc `due_date: null` là `#4` bị loại): `node scripts/try-request.js GET "/tasks?due_to=2026-12-10"` → HTTP 200, việc `#1, #2`.
13. Kết hợp nhiều bộ lọc (`q` không dấu và `done=false`): `node scripts/try-request.js GET "/tasks?q=dang nhap&done=false"` → HTTP 200, việc `#5`.
14. Kết hợp nhiều bộ lọc cho họp nhóm thứ Hai (`assignee_id`, `due_from`, `due_to`, `done`): `node scripts/try-request.js GET "/tasks?assignee_id=3&due_from=2026-12-08&due_to=2026-12-14&done=false"` → HTTP 200, việc `#5`.
15. Kết hợp nhiều bộ lọc nhưng không có việc nào thỏa tất cả: `node scripts/try-request.js GET "/tasks?assignee_id=2&done=true"` → HTTP 200, `[]` (mảng rỗng).
16. Đầu vào sai cho `assignee_id` (không phải số nguyên dương): `node scripts/try-request.js GET "/tasks?assignee_id=abc"` → HTTP 400, mã lỗi `INVALID_QUERY`.
17. Đầu vào sai cho `due_from` (không phải ngày có thật `YYYY-MM-DD`): `node scripts/try-request.js GET "/tasks?due_from=2026-02-30"` → HTTP 400, mã lỗi `INVALID_QUERY`.
18. Đầu vào sai khi `due_from > due_to`: `node scripts/try-request.js GET "/tasks?due_from=2026-12-20&due_to=2026-12-10"` → HTTP 400, mã lỗi `INVALID_QUERY`.
19. Tham số rỗng với bộ lọc giá trị xác định (`assignee_id=`): `node scripts/try-request.js GET "/tasks?assignee_id="` → HTTP 400, mã lỗi `INVALID_QUERY`.
20. Tham số lạ (không hỗ trợ): `node scripts/try-request.js GET "/tasks?foo=bar"` → HTTP 400, mã lỗi `INVALID_QUERY`.
21. Không truyền tham số nào vẫn trả nguyên danh sách: `node scripts/try-request.js GET /tasks` → HTTP 200, việc `#1, #2, #3, #4, #5, #6`.
22. Giữ phần cũ chạy đúng: `npm run check` → `Kiểm tên: 0 lỗi.`, 6/6 test qua hết (mã thoát 0).

## Ngoài phạm vi
- Tìm kiếm theo tên người phụ trách (lời chị Linh: để lần sau; đợt này chỉ lọc theo `assignee_id`).
- Sắp xếp danh sách kết quả (lời chị Linh: giữ thứ tự danh sách hiện nay).
- Chia trang (`page`, `limit`) danh sách trả về (lời chị Linh).
- Thay đổi cấu trúc JSON trả về của từng việc hoặc đổi tên trường sang camelCase (lời Hà, `AGENTS.md`).
- Giao diện màn hình "Việc của nhóm" trên app di động (việc của Hà).

## Quy tắc thiết kế đã chốt
- Các tham số query hợp lệ của `GET /tasks`: `q`, `done`, `assignee_id`, `due_from`, `due_to`. Mọi tham số khác trả HTTP 400 `INVALID_QUERY`.
- Chuẩn hóa từ khóa `q` và tên việc khi so khớp: bỏ dấu tiếng Việt (kể cả `đ`/`Đ` → `d`), đổi về chữ thường, cắt khoảng trắng đầu cuối và gộp nhiều khoảng trắng liên tiếp thành một dấu cách. Nếu `q` sau chuẩn hóa là rỗng thì không lọc theo tên.
- Kiểm tra đầu vào bằng hàm có sẵn trong `src/utils/`: `parseFlag` cho `done`, `parseId` cho `assignee_id`, `isValidDate` cho `due_from` và `due_to`.
- Phản hồi giữ nguyên dạng mảng JSON các object việc như `GET /tasks` hiện tại; cập nhật dòng `GET /tasks` trong `docs/api.md` khi cài đặt.
