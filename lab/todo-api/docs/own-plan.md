# Plan tự viết: tìm kiếm và lọc danh sách việc (GET /tasks)

**Spec:** `docs/specs/task-search-filter.md`

### Task 1: Hàm chuẩn hóa chuỗi và khớp từ khóa tìm kiếm

**Files:**
- Modify: `src/utils/input.js`

**Interfaces:**
- Consumes: không phụ thuộc task trước.
- Produces: `normalizeSearchText(text) -> string` (bỏ dấu tiếng Việt kể cả `đ`/`Đ` → `d`, chữ thường, gộp khoảng trắng thừa), `matchesQuery(title, queryText) -> boolean`.

- [ ] **Step 1: Thêm `normalizeSearchText` và `matchesQuery` vào `src/utils/input.js` (xuất thêm trong `module.exports`)**
- [ ] **Step 2: Kiểm tra**

Run: `node -e "const { matchesQuery } = require('./src/utils/input'); const tasks = require('./data/tasks.json'); console.log(tasks.filter(t => matchesQuery(t.title, '%20%20dang%20%20nhap%20'.replace(/%20/g, ' '))).map(t => t.id).join(','))"`
Expected: `1,5`

### Task 2: Kiểm tra hợp lệ tham số và lọc trong `handleListTasks`

**Files:**
- Modify: `src/routes/tasks.js`

**Interfaces:**
- Consumes: `normalizeSearchText`, `matchesQuery` (Task 1), cùng `parseId`, `parseFlag`, `isValidDate` có sẵn.
- Produces: `handleListTasks` hỗ trợ `q`, `done`, `assignee_id`, `due_from`, `due_to` và trả 400 `INVALID_QUERY` khi tham số lạ hoặc sai định dạng.

- [ ] **Step 1: Kiểm tra tên tham số query trong tập `{q, done, assignee_id, due_from, due_to}`, có khóa ngoài tập thì trả 400 `INVALID_QUERY`**
- [ ] **Step 2: Kiểm tra `done` (`parseFlag`), `assignee_id` (`parseId`), `due_from` và `due_to` (`isValidDate`, và `due_from <= due_to`); sai trả 400 `INVALID_QUERY`**
- [ ] **Step 3: Lọc lần lượt bằng logic AND (`q` rỗng thì bỏ qua; lọc theo hạn loại `due_date === null`)**
- [ ] **Step 4: Kiểm tra**

Run: `node scripts/try-request.js GET "/tasks?q=dang nhap&done=false"; node scripts/try-request.js GET "/tasks?assignee_id=3&due_from=2026-12-08&due_to=2026-12-14&done=false"; node scripts/try-request.js GET "/tasks?foo=bar"; node scripts/try-request.js GET "/tasks?due_from=2026-12-10&due_to=2026-12-14"`
Expected: lệnh 1 trả HTTP 200 việc `#5`; lệnh 2 trả HTTP 200 việc `#5`; lệnh 3 trả HTTP 400 mã lỗi `INVALID_QUERY`; lệnh 4 trả HTTP 200 việc `#2, #3, #5`.

### Task 3: Cập nhật `docs/api.md` và thêm test cho tìm kiếm và lọc

**Files:**
- Modify: `docs/api.md`
- Create: `test/tasks-search-filter.test.js`

**Interfaces:**
- Consumes: `handleListTasks` hỗ trợ tìm kiếm và lọc (Task 2).
- Produces: dòng `GET /tasks` mới trong `docs/api.md` và bộ test tự động cho các tiêu chí spec.

- [ ] **Step 1: Cập nhật dòng `GET /tasks` trong `docs/api.md` liệt kê `q`, `done`, `assignee_id`, `due_from`, `due_to`**
- [ ] **Step 2: Tạo `test/tasks-search-filter.test.js` dùng `startApp` kiểm các trường hợp biên (`q=đăng nhập`, `q=ĐĂNG NHẬP`, `q=`, `q=khongtontai`, `assignee_id=99`, `assignee_id=abc`, `due_from=2026-02-30`, `due_from=2026-12-20&due_to=2026-12-10`)**
- [ ] **Step 3: Kiểm tra**

Run: `npm run check; node scripts/try-request.js GET "/tasks?q=bao cao tuan"; node scripts/try-request.js GET "/tasks?q="; node scripts/try-request.js GET "/tasks?due_from=2026-12-14"; node scripts/try-request.js GET "/tasks?due_to=2026-12-10"; node scripts/try-request.js GET "/tasks?assignee_id=3"`
Expected: `Kiểm tên: 0 lỗi.`, tất cả test qua hết (`fail 0`); `q=bao cao tuan` HTTP 200 `#3`; `q=` HTTP 200 `#1..#6`; `due_from=2026-12-14` HTTP 200 `#3, #6`; `due_to=2026-12-10` HTTP 200 `#1, #2`; `assignee_id=3` HTTP 200 `#1, #5`.
