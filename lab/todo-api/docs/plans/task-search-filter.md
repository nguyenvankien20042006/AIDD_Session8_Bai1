**Spec:** `docs/specs/task-search-filter.md`

# Plan: tìm kiếm và lọc danh sách việc (`GET /tasks`)

> Chia thành 4 task nhỏ theo thứ tự phụ thuộc. Dừng cuối mỗi task để người giao việc đọc diff; không tự commit.

### Task 1: Thêm hàm chuẩn hóa và khớp từ khóa tên việc trong `src/utils/input.js`

**Files:**
- Modify: `src/utils/input.js`

**Interfaces:**
- Consumes: không phụ thuộc task trước.
- Produces:
  - `normalizeSearchText(text) -> string`: chuẩn hóa NFD, xóa dấu thanh/mũ, đổi `đ`/`Đ` thành `d`, chuyển chữ thường, `trim()` và gộp nhiều khoảng trắng liên tiếp thành một dấu cách.
  - `matchesTitle(title, queryText) -> boolean`: trả `true` nếu `normalizeSearchText(queryText)` rỗng hoặc là chuỗi con của `normalizeSearchText(title)`.

- [ ] **Step 1: Viết `normalizeSearchText` và `matchesTitle` trong `src/utils/input.js`, xuất thêm qua `module.exports`**
- [ ] **Step 2: Dừng để đọc diff (không commit)**
- [ ] **Step 3: Kiểm tra hàm chuẩn hóa và khớp tên trên `data/tasks.json`**

Run: `node -e "const { matchesTitle } = require('./src/utils/input'); const tasks = require('./data/tasks.json'); for (const q of ['đăng nhập', 'ĐĂNG NHẬP', 'dang nhap', 'bao cao tuan', '  dang  nhap ', '', 'khongtontai']) console.log(JSON.stringify(q), '->', tasks.filter(t => matchesTitle(t.title, q)).map(t => t.id).join(','));"`
Expected: `'đăng nhập' -> 1,5`, `'ĐĂNG NHẬP' -> 1,5`, `'dang nhap' -> 1,5`, `'bao cao tuan' -> 3`, `'  dang  nhap ' -> 1,5`, `'' -> 1,2,3,4,5,6`, `'khongtontai' -> ` (rỗng).

### Task 2: Tạo bộ kiểm tra và phân tích tham số query trong `src/utils/task-query.js`

**Files:**
- Create: `src/utils/task-query.js`

**Interfaces:**
- Consumes: `parseId`, `parseFlag` (`src/utils/input.js`, giữ nguyên từ Task 1), `isValidDate` (`src/utils/date.js`).
- Produces:
  - `parseTaskQuery(searchParams) -> { ok: true, filters: { q, done, assigneeId, dueFrom, dueTo } } | { ok: false, message: string }`: chỉ chấp nhận các khóa `q`, `done`, `assignee_id`, `due_from`, `due_to`; từ chối tham số lạ, giá trị `done` sai (`parseFlag === undefined`), `assignee_id` không nguyên dương hoặc rỗng (`parseId === null`), `due_from`/`due_to` không phải ngày `YYYY-MM-DD` hợp lệ (`!isValidDate`), hoặc `due_from > due_to`.

- [ ] **Step 1: Tạo `src/utils/task-query.js` (tên tệp thường nối gạch ngang theo `AGENTS.md`) cài đặt `parseTaskQuery`**
- [ ] **Step 2: Dừng để đọc diff (không commit)**
- [ ] **Step 3: Kiểm tra `parseTaskQuery` với tham số hợp lệ và không hợp lệ**

Run: `node -e "const { parseTaskQuery } = require('./src/utils/task-query'); for (const qs of ['q=dang+nhap&done=false', 'assignee_id=3&due_from=2026-12-08&due_to=2026-12-14', 'assignee_id=abc', 'assignee_id=', 'due_from=2026-02-30', 'due_from=2026-12-20&due_to=2026-12-10', 'foo=bar']) console.log(qs, '->', JSON.stringify(parseTaskQuery(new URLSearchParams(qs))));"`
Expected: 2 chuỗi đầu trả `"ok":true`; 5 chuỗi sau (`assignee_id=abc`, `assignee_id=`, `due_from=2026-02-30`, `due_from=2026-12-20&due_to=2026-12-10`, `foo=bar`) trả `"ok":false`.

### Task 3: Nối bộ lọc vào `handleListTasks` và cập nhật `docs/api.md`

**Files:**
- Modify: `src/routes/tasks.js`
- Modify: `docs/api.md`

**Interfaces:**
- Consumes: `matchesTitle` (Task 1), `parseTaskQuery` (Task 2).
- Produces: `GET /tasks` hỗ trợ đầy đủ 5 tham số lọc theo logic AND (loại `due_date === null` khi lọc theo hạn) và trả HTTP 400 `INVALID_QUERY` khi lỗi; dòng `GET /tasks` trong `docs/api.md` liệt kê đủ `q`, `done`, `assignee_id`, `due_from`, `due_to`.

- [ ] **Step 1: Trong `handleListTasks` (`src/routes/tasks.js`), gọi `parseTaskQuery(query)`; nếu `!ok` trả `sendError(res, 400, 'INVALID_QUERY', message)`; lọc lần lượt theo `q` (`matchesTitle`), `done`, `assigneeId`, `dueFrom` (`t.due_date !== null && t.due_date >= dueFrom`), `dueTo` (`t.due_date !== null && t.due_date <= dueTo`)**
- [ ] **Step 2: Cập nhật dòng `GET /tasks` trong `docs/api.md` mô tả `q`, `done`, `assignee_id`, `due_from`, `due_to` và lỗi 400 `INVALID_QUERY`**
- [ ] **Step 3: Dừng để đọc diff (không commit)**
- [ ] **Step 4: Kiểm tra từng tiêu chí HTTP qua `scripts/try-request.js`**

Run: `node scripts/try-request.js GET /tasks; node scripts/try-request.js GET "/tasks?q=đăng nhập"; node scripts/try-request.js GET "/tasks?q=ĐĂNG NHẬP"; node scripts/try-request.js GET "/tasks?q=dang nhap"; node scripts/try-request.js GET "/tasks?q=bao cao tuan"; node scripts/try-request.js GET "/tasks?q=%20%20dang%20%20nhap%20"; node scripts/try-request.js GET "/tasks?q="; node scripts/try-request.js GET "/tasks?q=khongtontai"; node scripts/try-request.js GET "/tasks?assignee_id=3"; node scripts/try-request.js GET "/tasks?assignee_id=99"; node scripts/try-request.js GET "/tasks?due_from=2026-12-10&due_to=2026-12-14"; node scripts/try-request.js GET "/tasks?due_from=2026-12-14"; node scripts/try-request.js GET "/tasks?due_to=2026-12-10"; node scripts/try-request.js GET "/tasks?q=dang nhap&done=false"; node scripts/try-request.js GET "/tasks?assignee_id=3&due_from=2026-12-08&due_to=2026-12-14&done=false"; node scripts/try-request.js GET "/tasks?assignee_id=2&done=true"; node scripts/try-request.js GET "/tasks?assignee_id=abc"; node scripts/try-request.js GET "/tasks?due_from=2026-02-30"; node scripts/try-request.js GET "/tasks?due_from=2026-12-20&due_to=2026-12-10"; node scripts/try-request.js GET "/tasks?assignee_id="; node scripts/try-request.js GET "/tasks?foo=bar"`
Expected: `GET /tasks` và `q=` trả HTTP 200 `#1..#6`; `q=đăng nhập`, `q=ĐĂNG NHẬP`, `q=dang nhap`, `q=%20%20dang%20%20nhap%20`, `assignee_id=3` trả HTTP 200 `#1, #5`; `q=bao cao tuan` trả HTTP 200 `#3`; `q=khongtontai`, `assignee_id=99`, `assignee_id=2&done=true` trả HTTP 200 `[]`; `due_from=2026-12-10&due_to=2026-12-14` trả HTTP 200 `#2, #3, #5`; `due_from=2026-12-14` trả HTTP 200 `#3, #6`; `due_to=2026-12-10` trả HTTP 200 `#1, #2`; `q=dang nhap&done=false` và `assignee_id=3&due_from=2026-12-08&due_to=2026-12-14&done=false` trả HTTP 200 `#5`; `assignee_id=abc`, `due_from=2026-02-30`, `due_from=2026-12-20&due_to=2026-12-10`, `assignee_id=`, `foo=bar` trả HTTP 400 `INVALID_QUERY`.

### Task 4: Viết test tự động mới trong `test/task-search-filter.test.js` và chạy kiểm tra tên + test cũ

**Files:**
- Create: `test/task-search-filter.test.js`

**Interfaces:**
- Consumes: `handleListTasks` (Task 3), `startApp` (`test/test-helpers.js`).
- Produces: tệp test độc lập kiểm tra tìm kiếm, lọc kết hợp, trường hợp biên và 400 `INVALID_QUERY`.

- [ ] **Step 1: Tạo `test/task-search-filter.test.js` dùng `startApp` (không sửa các tệp test cũ theo `AGENTS.md`)**
- [ ] **Step 2: Dừng để đọc diff (không commit)**
- [ ] **Step 3: Chạy kiểm tra tên và toàn bộ test**

Run: `npm run check`
Expected: `Kiểm tên: 0 lỗi.`, 6 test cũ và bộ test mới đều qua hết (`fail 0`, mã thoát 0).
