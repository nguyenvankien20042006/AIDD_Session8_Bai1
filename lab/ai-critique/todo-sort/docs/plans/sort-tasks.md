# Sắp xếp danh sách việc Implementation Plan

> Plan đã sửa sau khi phản biện spec và plan của agent. Làm xong mỗi task dừng để đọc diff, không tự commit.

**Goal:** `GET /tasks` nhận tham số `sort` (`due_date`, `-due_date`, `title`, `-title`), xử lý cả `due_date: null`, kết hợp với `done=false`, và trả 400 `INVALID_QUERY` khi `sort` sai hoặc rỗng.

**Architecture:** Thêm `src/utils/sort.js` chứa `compareByDue`, `compareByTitle` và `sortTasks`; `handleListTasks` lọc `done` trước, kiểm tra hợp lệ `sort` rồi gọi `sortTasks`.

**Tech Stack:** Node 22, CommonJS, `node:http`, không gói npm.

**Spec:** `docs/specs/sort-tasks.md`

## Global Constraints

- Tham số snake_case; lỗi qua `sendError` với mã có sẵn (`INVALID_QUERY`).
- Tệp mới trong `src/` viết thường nối gạch ngang; `src/routes/*.js` chỉ xuất hàm `handle...`.
- Không sửa `data/`, test có sẵn; không cài gói npm; không commit, xong mỗi task dừng để đọc diff.

---

### Task 1: Viết các hàm so sánh và sắp xếp trong `src/utils/sort.js`

**Files:**
- Create: `src/utils/sort.js`

**Interfaces:**
- Consumes: không phụ thuộc task trước.
- Produces:
  - `compareByDue(a, b) -> number`: nếu một việc có `due_date === null` thì đẩy về sau; nếu cả hai đều `null` hoặc trùng `due_date` thì so `a.id - b.id`; ngược lại so hai chuỗi `YYYY-MM-DD`.
  - `compareByTitle(a, b) -> number`: so `a.title.localeCompare(b.title, 'vi')`, bằng nhau thì so `a.id - b.id`.
  - `sortTasks(tasks, sortParam) -> Array`: sao chép mảng (không sửa mảng gốc) và sắp xếp theo `due_date`, `-due_date` (vẫn giữ `due_date === null` ở cuối), `title`, `-title`.

- [ ] **Step 1: Viết `compareByDue`, `compareByTitle`, `sortTasks` trong `src/utils/sort.js` (xử lý đủ `due_date === null` tránh lỗi `TypeError` khi gọi `.localeCompare`)**
- [ ] **Step 2: Kiểm bằng lệnh trên đủ 6 việc của `data/tasks.json`**

Run: `node -e "const { sortTasks } = require('./src/utils/sort'); const t = require('./data/tasks.json'); for (const s of ['due_date', '-due_date', 'title', '-title']) console.log(s, '->', sortTasks(t, s).map(x => x.id).join(','));"`
Expected: `due_date -> 1,2,5,3,6,4`, `-due_date -> 6,3,5,2,1,4`, `title -> 2,1,4,3,5,6`, `-title -> 6,5,3,4,1,2`.

- [ ] **Step 3: Dừng để đọc diff** (không commit)

### Task 2: Kiểm tra hợp lệ `sort` và tích hợp vào `handleListTasks`

**Files:**
- Modify: `src/routes/tasks.js`

**Interfaces:**
- Consumes: `sortTasks` (Task 1).
- Produces: `handleListTasks` lọc `done` như cũ, kiểm tra `sort` trong tập `{'due_date', '-due_date', 'title', '-title'}` (sai hoặc rỗng trả HTTP 400 `INVALID_QUERY`) và sắp xếp bằng `sortTasks`.

- [ ] **Step 1: Trong `handleListTasks`, nếu `query.has('sort')` kiểm tra giá trị thuộc `['due_date', '-due_date', 'title', '-title']`, nếu không trả `sendError(res, 400, 'INVALID_QUERY', 'Tham số sort chỉ nhận due_date, -due_date, title hoặc -title.')`**
- [ ] **Step 2: Sau bước lọc `done`, nếu có `sort` thì gán `tasks = sortTasks(tasks, sort)` rồi gửi JSON 200**
- [ ] **Step 3: Kiểm tra các đường dẫn hợp lệ, kết hợp `done=false` và đầu vào sai qua `scripts/try-request.js`**

Run: `node scripts/try-request.js GET /tasks; node scripts/try-request.js GET "/tasks?sort=due_date"; node scripts/try-request.js GET "/tasks?sort=-due_date"; node scripts/try-request.js GET "/tasks?sort=title"; node scripts/try-request.js GET "/tasks?sort=-title"; node scripts/try-request.js GET "/tasks?done=false&sort=due_date"; node scripts/try-request.js GET "/tasks?sort=priority"; node scripts/try-request.js GET "/tasks?sort="`
Expected: `GET /tasks` trả HTTP 200 `#1..#6`; `due_date` trả HTTP 200 `#1, #2, #5, #3, #6, #4`; `-due_date` trả HTTP 200 `#6, #3, #5, #2, #1, #4`; `title` trả HTTP 200 `#2, #1, #4, #3, #5, #6`; `-title` trả HTTP 200 `#6, #5, #3, #4, #1, #2`; `done=false&sort=due_date` trả HTTP 200 `#2, #5, #3, #6, #4`; `sort=priority` và `sort=` đều trả HTTP 400 với mã lỗi `INVALID_QUERY`.

- [ ] **Step 4: Dừng để đọc diff** (không commit)

### Task 3: Cập nhật `docs/api.md`, viết test cho trường hợp biên và kiểm tra hồi quy

**Files:**
- Modify: `docs/api.md`
- Create: `test/tasks-sort.test.js`

**Interfaces:**
- Consumes: `handleListTasks` đã hỗ trợ `sort` (Task 2), `startApp` (`test/test-helpers.js`).
- Produces: dòng `GET /tasks` trong `docs/api.md` có mô tả `sort` và bộ test trong `test/tasks-sort.test.js` kiểm tra cả trùng hạn, `due_date: null`, tiếng Việt, kết hợp `done=false` và `INVALID_QUERY`.

- [ ] **Step 1: Thêm mô tả `sort=due_date|-due_date|title|-title` vào dòng `GET /tasks` của `docs/api.md`**
- [ ] **Step 2: Tạo `test/tasks-sort.test.js` dùng `startApp` kiểm tra các tiêu chí spec và trường hợp hai việc trùng `due_date` giữ thứ tự theo `id`**
- [ ] **Step 3: Chạy kiểm tra tên và toàn bộ test**

Run: `npm run check`
Expected: `Kiểm tên: 0 lỗi.`, 6 test cũ và test mới đều qua hết (`fail 0`, mã thoát 0).

- [ ] **Step 4: Dừng để đọc diff** (không commit)
