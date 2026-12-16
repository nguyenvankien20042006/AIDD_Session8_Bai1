# So sánh plan tự viết và plan của agent

Mức AI: AI-0 (tự viết, không nhờ AI; thực hiện trong môn AI-Driven Development). Phần Nâng cao.

Lấy số bằng lệnh `node check.mjs compare-plans todo-api` (đứng ở thư mục `lab/`), chép đúng số vào bảng.

## 1. Bảng số liệu

| Tiêu chí | Plan tự viết | Plan của agent |
|---|---|---|
| Số task | 3 | 4 |
| Task có lệnh kiểm và kết quả mong đợi | 3 | 4 |
| Task kiểm mơ hồ hoặc không có lệnh kiểm | 0 | 0 |
| Tham chiếu tới task chưa làm (sai thứ tự) | 0 | 0 |
| Tiêu chí của spec có lệnh kiểm trong plan | 19/20 | 20/20 |
| Số dòng của plan | 52 | 74 |

## 2. Từng điểm khác nhau

Mỗi điểm khác một dòng (ít nhất 2 dòng): plan nào tốt hơn ở điểm đó, dẫn tên task cụ thể.

| Điểm khác (tiêu chí, tự viết, agent) | Task cụ thể | Giải thích |
|---|---|---|
| Tách nhỏ bước kiểm tra tham số (Độ chia task: 3 vs 4) | Tự viết `Task 2` vs Agent `Task 2` & `Task 3` | Plan của agent tách riêng `Task 2` (tạo `src/utils/task-query.js` và test `parseTaskQuery`) khỏi `Task 3` (nối vào `handleListTasks` và sửa `docs/api.md`), nên dễ đọc diff và cô lập lỗi parse query hơn so với gộp cả kiểm tra hợp lệ lẫn lọc trong `Task 2` tự viết. |
| Độ phủ tiêu chí qua lệnh `try-request.js` (19/20 vs 20/20) | Tự viết `Task 2` & `Task 3` vs Agent `Task 3` | Plan tự viết thiếu kiểm tra trường hợp kết hợp không có kết quả `/tasks?assignee_id=2&done=true` nên đạt 19/20; plan của agent gọi đủ cả 20/20 truy vấn trong `Task 3`, đối chiếu trực tiếp với mọi tiêu chí của spec. |
| Độ ngắn gọn và tập trung (52 dòng vs 74 dòng) | Toàn bộ `docs/own-plan.md` vs `docs/plans/task-search-filter.md` | Plan tự viết gọn hơn (52 dòng so với 74 dòng) và giữ nguyên các hàm trong `src/utils/input.js` mà không tạo tệp mới, phù hợp khi phạm vi nhỏ; tuy nhiên plan của agent rõ ràng hơn ở phần `Interfaces` và bước dừng đọc diff sau mỗi task. |

## 3. Kết luận

- Plan tự viết gồm 3 task (52 dòng), còn plan của agent gồm 4 task (74 dòng); cả hai đều đạt 0 task kiểm mơ hồ và 0 lỗi thứ tự phụ thuộc.
- Độ phủ tiêu chí spec của plan tự viết là 19/20, thấp hơn 1 tiêu chí so với mức 20/20 của plan của agent vì một số trường hợp biên được đẩy sang file test thay vì lệnh `try-request.js` trong `Run:`.
- Việc agent tách riêng 1 task tạo module `parseTaskQuery` giúp mỗi task có trách nhiệm hẹp hơn so với cách gộp kiểm tra query và lọc vào chung Task 2 ở plan tự viết.
- Lần sau tự viết plan, mình sẽ rà đủ danh sách truy vấn trong spec để đạt độ phủ 20/20 ngay ở các dòng `Run:` và tách phần phân tích/kiểm tra tham số thành task riêng khi có từ 4 tham số trở lên.
