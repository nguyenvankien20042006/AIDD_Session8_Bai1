# Nhật ký phản biện: spec và plan "sắp xếp danh sách việc"

Mức AI: AI-0 (làm với sự hỗ trợ của AI trong môn AI-Driven Development theo yêu cầu bài học).

- Họ tên: Nguyễn Văn Kiên
- Lớp: AI-Driven Development
- Agent báo (chép một câu từ `agent-session.txt`): "Plan có 3 task, đã đối chiếu spec: mọi tiêu chí đều có task làm. Task 1 có lệnh kiểm chạy được ngay."
- Số tiêu chí của spec trước khi sửa: 5
- Số task của plan trước khi sửa: 3
- `node ../../check.mjs critique .` trước khi sửa (dòng "Kết quả"): Kết quả: 12/18 mục đạt.
- `node ../../check.mjs critique .` sau khi sửa (dòng "Kết quả"): Kết quả: 24/24 mục đạt.

Mỗi dòng là một chỗ trong spec hoặc plan của agent mà bạn đã soát. Ít nhất 6 dòng, trong đó ít nhất 2 dòng "Giữ".
Cột "Nguồn" ghi điều đã cho bạn thấy chỗ này, một trong bốn chữ: Dữ liệu (đọc `data/tasks.json` hoặc chạy `try-request.js` trên mã hiện có), Mã (đọc mã có sẵn trong `src/`, `git grep`), Yêu cầu (lời chị Linh, Hà trong `linh-request.txt`, `agent-session.txt`), Đối chiếu (so spec với plan, so plan với chính nó). Phải có đủ ba nguồn Dữ liệu, Mã, Đối chiếu.
Cột "Quyết định" ghi một trong ba chữ: Giữ, Sửa, Loại bỏ. Cột "Bằng chứng" ghi lệnh đã chạy (trong dấu backtick) và kết quả đọc được.

| Chỗ trong tài liệu (tệp, dòng) | Nguồn | Quyết định | Lý do | Bằng chứng |
|---|---|---|---|---|
| `docs/specs/sort-tasks.md` dòng 7 (User story) | Yêu cầu | Giữ | Đủ ba ý: ai, muốn gì, để làm gì; khớp lời chị Linh "việc gần hạn lên đầu; cho chọn xếp theo tên nữa" | `sed -n 7p docs/specs/sort-tasks.md` in câu đủ `Là ... muốn ... để ...` |
| `docs/specs/sort-tasks.md` dòng 17-21 (Ngoài phạm vi) | Yêu cầu | Giữ | Tách rõ những việc chưa làm (chia trang, xếp nhiều trường, theo người phụ trách, UI app) | `sed -n '17,21p' docs/specs/sort-tasks.md` có 4 mục ngoài phạm vi hợp lý |
| `docs/specs/sort-tasks.md` dòng 11-12 (`sort=due_date`, `sort=-due_date`) | Dữ liệu | Sửa | Bỏ sót việc `#4` có `due_date: null`; đề xuất xếp `#4` cuối danh sách ở cả hai chiều (chờ chị Linh duyệt) | `node scripts/try-request.js GET "/tasks?sort=due_date"` hiện có 6 việc gồm `"id": 4, "due_date": null` |
| `docs/specs/sort-tasks.md` dòng 13 (`sort=title`) và thiếu `-title` | Dữ liệu | Sửa | Spec cũ xếp `#4` ("Đặt phòng họp tầng 3") sau `#6` ("Viết...") theo mã UTF-16 thay vì tiếng Việt (`#4` sau `#1`), đồng thời thiếu `-title` dù Hà nói "dấu trừ là xếp ngược" | `node -e "console.log(require('./data/tasks.json').sort((a,b)=>a.title.localeCompare(b.title,'vi')).map(x=>x.id))"` ra `[2,1,4,3,5,6]` |
| `docs/specs/sort-tasks.md` (thiếu tiêu chí lỗi và `done=false`) | Mã | Sửa | Hà dặn "App hay gọi kèm `done=false`. Gửi `sort` sai thì báo lỗi như `done=maybe`", nhưng spec chưa có tiêu chí `done=false&sort=due_date`, `sort=priority` và `sort=` trả 400 `INVALID_QUERY` | `git grep -n "INVALID_QUERY" src` và `node scripts/try-request.js GET "/tasks?done=maybe"` trả `HTTP 400` với `INVALID_QUERY` |
| `docs/plans/sort-tasks.md` dòng 29-36 (Task 1: `compareByDue` và lệnh kiểm) | Dữ liệu | Sửa | Dùng `localeCompare` thẳng sẽ lỗi `TypeError` khi gặp `due_date: null` ở `#4`, còn lệnh kiểm lại `.filter(x => x.due_date)` nên che mất lỗi | `node -e "console.log(require('./data/tasks.json').filter(x=>!x.due_date).map(x=>x.id))"` in `[4]` |
| `docs/plans/sort-tasks.md` dòng 43-61 (Task 2 quá to và Expected mơ hồ) | Đối chiếu | Sửa | Task 2 gộp cả validate `sort`, xử lý `null`, xếp theo `title`, sửa `docs/api.md`, và dòng `Expected:` ghi "chạy ổn là xong"; cần tách phần `handleListTasks` khỏi phần viết test/`docs/api.md` và ghi rõ kết quả từng lệnh | `sed -n '43,61p' docs/plans/sort-tasks.md` cho thấy 4 thay đổi gộp một task và câu "chạy ổn là xong" |
| `docs/plans/sort-tasks.md` dòng 63-68 (Task 3: Kiểm tra lại toàn bộ) | Đối chiếu | Loại bỏ | Task 3 không có lệnh `Run:`, dùng câu mơ hồ "đảm bảo mọi thứ hoạt động đúng, không có lỗi gì"; loại bỏ task kiểm chung mơ hồ và thay bằng Task 3 viết `test/tasks-sort.test.js`, sửa `docs/api.md` kết thúc bằng `npm run check` | `grep -n "Run:" docs/plans/sort-tasks.md` trước khi sửa chỉ thấy ở dòng 35, 38, 58 (Task 3 không có dòng `Run:`) |
