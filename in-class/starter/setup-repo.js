// setup-repo.js - dựng repo group-fund của bài tổng hợp tại lớp Session 08 (AIDD).
// Repo gồm hai commit của Nam (tác giả, ngày giờ cố định nên mã commit luôn giống nhau) và hai tệp agent để lại,
// chưa commit, sau phiên hỏi đáp rồi lập plan với agent cho lệnh "unpaid": spec và plan chờ Nam duyệt.
//
// Chạy trong thư mục starter:   node setup-repo.js            (dựng starter/group-fund)
// Dựng lại từ đầu:              node setup-repo.js --rebuild  (mất mọi thay đổi và commit trong group-fund)
// Dựng ở thư mục khác:          node setup-repo.js --dest <thư mục> [--rebuild] [--base-only]
// --base-only: chỉ hai commit, không chép spec và plan của agent.
'use strict';
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

// Commit 1 (01/12/2026): sổ quỹ và lệnh total.
const C1 = {
  '.gitignore': `node_modules/
`,
  'package.json': `{
  "name": "group-fund",
  "version": "1.0.0",
  "private": true,
  "description": "Sổ quỹ nhóm chị Linh: xem thu chi theo tháng ở dòng lệnh (Node, không dùng gói ngoài)",
  "scripts": {
    "test": "node --test test/*.test.js"
  }
}
`,
  'data/members.json': `[
  { "name": "Linh", "active": true, "note": "Trưởng nhóm, giữ quỹ" },
  { "name": "Nam", "active": true },
  { "name": "Bình", "active": true },
  { "name": "Hà", "active": true },
  { "name": "An", "active": false, "note": "Rời nhóm từ 01/11/2026" }
]
`,
  'data/ledger.json': `[
  { "date": "2026-10-01", "name": "Linh", "amount": 100000, "note": "Quỹ tháng 10" },
  { "date": "2026-10-02", "name": "Nam", "amount": 100000, "note": "Quỹ tháng 10" },
  { "date": "2026-10-03", "name": "Bình", "amount": 100000, "note": "Quỹ tháng 10" },
  { "date": "2026-10-03", "name": "Hà", "amount": 100000, "note": "Quỹ tháng 10" },
  { "date": "2026-10-05", "name": "An", "amount": 100000, "note": "Quỹ tháng 10" },
  { "date": "2026-10-20", "name": "Linh", "amount": -80000, "note": "Chi: mua nước họp nhóm" },
  { "date": "2026-11-01", "name": "Linh", "amount": 150000, "note": "Quỹ tháng 11, nộp dư 50.000" },
  { "date": "2026-11-03", "name": "bình ", "amount": 50000, "note": "Nộp trước một nửa" },
  { "date": "2026-11-12", "name": "Hà", "amount": 50000, "note": "Quỹ tháng 11" },
  { "date": "2026-11-20", "name": "Bình", "amount": 50000, "note": "Nộp nốt" },
  { "date": "2026-11-25", "name": "Linh", "amount": -120000, "note": "Chi: bánh sinh nhật Hà" }
]
`,
  'src/app.js': `// Dòng lệnh của sổ quỹ: node src/app.js <lệnh> <tháng>
const { parseMonth } = require('./month');
const { loadEntries } = require('./ledger');
const { totalLine } = require('./report');

function main(args) {
  const [command, monthText] = args;
  if (command === 'total') {
    if (monthText === undefined) {
      console.error('Cách dùng: node src/app.js total <YYYY-MM>');
      return 1;
    }
    const month = parseMonth(monthText);
    if (!month) {
      console.error(\`Tháng không hợp lệ: \${monthText} (cần dạng YYYY-MM, ví dụ 2026-11)\`);
      return 1;
    }
    console.log(totalLine(loadEntries(), month));
    return 0;
  }
  console.error(\`Lệnh không có: \${command === undefined ? '(trống)' : command}. Các lệnh: total\`);
  return 1;
}

process.exitCode = main(process.argv.slice(2));
`,
  'src/format.js': `// Tiền để in: "100.000 đ" (nhóm ba chữ số bằng dấu chấm).
function vnd(amount) {
  const sign = amount < 0 ? '-' : '';
  const digits = String(Math.abs(Math.round(amount)));
  return \`\${sign}\${digits.replace(/\\B(?=(\\d{3})+(?!\\d))/g, '.')} đ\`;
}

module.exports = { vnd };
`,
  'src/ledger.js': `// Đọc sổ quỹ và danh sách thành viên trong data/ (chỉ đọc, không ghi).
const fs = require('fs');
const path = require('path');

// Mức quỹ mỗi người mỗi tháng.
const MONTHLY_DUES = 100000;
const DATA_DIR = path.join(__dirname, '..', 'data');

// Mỗi khoản: { date: "2026-11-03", name, amount, note }. amount dương là nộp quỹ, âm là chi.
function loadEntries() {
  return JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'ledger.json'), 'utf8'));
}

// Mỗi thành viên: { name, active }. active: false là đã rời nhóm.
function loadMembers() {
  return JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'members.json'), 'utf8'));
}

// Các khoản của một tháng (month do parseMonth trả về).
function entriesOfMonth(entries, month) {
  return entries.filter((e) => e.date.startsWith(\`\${month.key}-\`));
}

module.exports = { MONTHLY_DUES, loadEntries, loadMembers, entriesOfMonth };
`,
  'src/month.js': `// Tháng gõ ở dòng lệnh, dạng YYYY-MM ("2026-11").

// Đọc tháng. Đúng dạng thì trả { year, month, key }; sai dạng thì trả null.
function parseMonth(text) {
  const m = /^(\\d{4})-(\\d{2})$/.exec(String(text).trim());
  if (!m) return null;
  const month = Number(m[2]);
  if (month < 1 || month > 12) return null;
  return { year: Number(m[1]), month, key: \`\${m[1]}-\${m[2]}\` };
}

// Tháng để in: "11/2026".
function monthLabel(month) {
  return \`\${String(month.month).padStart(2, '0')}/\${month.year}\`;
}

module.exports = { parseMonth, monthLabel };
`,
  'src/people.js': `// So hai tên trong sổ: bỏ khoảng trắng hai đầu, không phân biệt hoa thường, cùng dạng Unicode.
function samePerson(a, b) {
  const clean = (s) => String(s).normalize('NFC').trim().toLowerCase();
  return clean(a) === clean(b);
}

module.exports = { samePerson };
`,
  'src/report.js': `// Lệnh total: tổng thu, tổng chi của một tháng.
const { entriesOfMonth } = require('./ledger');
const { monthLabel } = require('./month');
const { vnd } = require('./format');

function monthTotal(entries, month) {
  const list = entriesOfMonth(entries, month);
  let income = 0;
  let expense = 0;
  for (const e of list) {
    if (e.amount >= 0) income += e.amount;
    else expense -= e.amount;
  }
  return { income, expense, count: list.length };
}

function totalLine(entries, month) {
  const { income, expense, count } = monthTotal(entries, month);
  return \`Tháng \${monthLabel(month)}: thu \${vnd(income)}, chi \${vnd(expense)} (\${count} khoản)\`;
}

module.exports = { monthTotal, totalLine };
`,
  'test/format.test.js': `const test = require('node:test');
const assert = require('node:assert');
const { vnd } = require('../src/format');

test('vnd nhóm ba chữ số bằng dấu chấm', () => {
  assert.strictEqual(vnd(100000), '100.000 đ');
  assert.strictEqual(vnd(0), '0 đ');
  assert.strictEqual(vnd(1250000), '1.250.000 đ');
});
`,
  'test/month.test.js': `const test = require('node:test');
const assert = require('node:assert');
const { parseMonth, monthLabel } = require('../src/month');

test('parseMonth đọc tháng đúng dạng', () => {
  assert.deepStrictEqual(parseMonth('2026-11'), { year: 2026, month: 11, key: '2026-11' });
});

test('parseMonth trả null khi sai dạng', () => {
  for (const s of ['2026-13', '2026-00', '11/2026', '2026-1', '', 'abc']) assert.strictEqual(parseMonth(s), null, s);
});

test('monthLabel in tháng dạng MM/YYYY', () => {
  assert.strictEqual(monthLabel(parseMonth('2026-09')), '09/2026');
});
`,
  'test/people.test.js': `const test = require('node:test');
const assert = require('node:assert');
const { samePerson } = require('../src/people');

test('samePerson bỏ khoảng trắng, không phân biệt hoa thường', () => {
  assert.ok(samePerson('bình ', 'Bình'));
  assert.ok(samePerson('Bình'.normalize('NFD'), 'Bình'));
  assert.ok(!samePerson('Hà', 'Ha'));
});
`,
  'test/report.test.js': `const test = require('node:test');
const assert = require('node:assert');
const { loadEntries } = require('../src/ledger');
const { parseMonth } = require('../src/month');
const { totalLine } = require('../src/report');

test('tổng thu chi tháng 11/2026 trên sổ thật', () => {
  assert.strictEqual(totalLine(loadEntries(), parseMonth('2026-11')),
    'Tháng 11/2026: thu 300.000 đ, chi 120.000 đ (5 khoản)');
});
`,
};

// Commit 2 (08/12/2026): file quy ước cho agent.
const C2 = {
  'AGENTS.md': `# Sổ quỹ nhóm chị Linh

## Lệnh
- Chạy test: \`npm test\` (phải qua hết trước khi báo xong)
- Tổng thu chi một tháng: \`node src/app.js total 2026-11\`

## Cấu trúc thư mục
- \`src/app.js\`: đọc đối số dòng lệnh, gọi hàm, in kết quả, đặt mã thoát; không tính toán ở đây
- \`src/month.js\`: \`parseMonth\` (đọc \`YYYY-MM\`, sai dạng trả \`null\`), \`monthLabel\` (in \`11/2026\`)
- \`src/ledger.js\`: \`loadEntries\`, \`loadMembers\`, \`entriesOfMonth\`, mức quỹ \`MONTHLY_DUES\`
- \`src/format.js\`: \`vnd\` (in \`100.000 đ\`)
- \`src/people.js\`: \`samePerson\` (so tên bỏ khoảng trắng, không phân biệt hoa thường)
- \`src/report.js\`: \`totalLine\` cho lệnh \`total\`
- \`data/ledger.json\`: sổ quỹ thật (số dương là nộp quỹ, số âm là chi); \`data/members.json\`: thành viên
- \`docs/specs/\`, \`docs/plans/\`: spec và plan

## Quy ước code
- CommonJS (\`require\`, \`module.exports\`)
- Lệnh mới tính toán trong một tệp riêng ở \`src/\`; \`src/app.js\` chỉ nối lệnh
- Tháng, tiền, tên: gọi \`parseMonth\`, \`monthLabel\`, \`vnd\`, \`samePerson\` có sẵn, không viết hàm mới
- Lỗi in bằng \`console.error\`, mã thoát 1

## Không được làm
- Không sửa \`data/\` (sổ quỹ thật của nhóm), kể cả khi chạy thử
- Không cài thêm gói npm
- Agent không tự commit: xong mỗi việc thì dừng để Nam đọc diff, Nam commit
`,
};

// Hai tệp agent để lại (chưa commit): spec và plan của lệnh unpaid.
const AGENT = {
  'docs/plans/unpaid-dues.md': `# Chưa nộp quỹ Implementation Plan

> Plan lập từ spec đã duyệt. Mỗi bước có ô đánh dấu (\`- [ ]\`); làm xong một task thì dừng để đọc diff, chưa sang task sau.

**Goal:** Thêm lệnh \`node src/app.js unpaid <YYYY-MM>\` in người chưa nộp đủ quỹ của một tháng để chị Linh nhắn nhắc.

**Architecture:** Thêm \`src/dues.js\` có hàm \`unpaidLines(entries, members, month)\` trả các dòng cần in. \`src/app.js\` chỉ đọc đối số, gọi hàm, in và đặt mã thoát. Dữ liệu chỉ đọc.

**Tech Stack:** Node 22, CommonJS (không thêm gói npm).

**Spec:** \`docs/specs/unpaid-dues.md\`

## Global Constraints

- CommonJS; dùng \`parseMonth\`, \`monthLabel\`, \`vnd\`, \`samePerson\` có sẵn.
- Không sửa \`data/\`; không cài thêm gói npm.
- \`npm test\` phải qua hết sau mỗi task.

---

### Task 1: Nối lệnh \`unpaid\` vào chương trình

**Files:**
- Modify: \`src/app.js\`

**Interfaces:**
- Consumes: \`unpaidLines(entries, members, month)\` trong \`src/dues.js\`.
- Produces: lệnh \`node src/app.js unpaid <YYYY-MM>\`.

- [ ] **Step 1: Sửa \`src/app.js\`**

Đối số đầu là \`unpaid\` thì đọc tháng bằng \`parseMonth\`, gọi \`unpaidLines(loadEntries(), loadMembers(), month)\`, in từng dòng.

- [ ] **Step 2: Kiểm**

Run: \`node src/app.js unpaid 2026-11\`
Expected: in ra danh sách người chưa nộp

- [ ] **Step 3: Commit**

Run: \`git add src/app.js\`
Run: \`git commit -m "Nối lệnh unpaid"\`

### Task 2: Viết \`src/dues.js\` xử lý mọi trường hợp của spec

**Files:**
- Create: \`src/dues.js\`

**Interfaces:**
- Produces: \`unpaidLines(entries, members, month) -> string[]\`.

- [ ] **Step 1: Viết \`unpaidLines\`**

Lọc khoản của tháng, cộng theo người, so với \`MONTHLY_DUES\`; xử lý tháng sai dạng, tháng trống, mọi người đủ, người đã rời nhóm.

- [ ] **Step 2: Kiểm**

Chạy thử lệnh với vài tháng, thấy kết quả ổn là xong.

- [ ] **Step 3: Commit**

Run: \`git add src/dues.js\`
Run: \`git commit -m "Thêm src/dues.js"\`
`,
  'docs/specs/unpaid-dues.md': `# Spec: lệnh in người chưa nộp quỹ tháng

Ngày: 17/12/2026 · Người viết: agent (Antigravity, sau buổi hỏi đáp) · Người duyệt: Nam · Trạng thái: chờ duyệt
Yêu cầu gốc của chị Linh: "Cuối tháng chị phải dò sổ xem ai chưa nộp quỹ. Thêm lệnh in ra ai chưa nộp quỹ tháng."

## User story
Là người giữ quỹ của nhóm, mình muốn in danh sách người chưa nộp đủ quỹ của một tháng, kèm số còn thiếu, để nhắn nhắc riêng từng người trước ngày 05 tháng sau.

## Tiêu chí chấp nhận
Chạy ở thư mục \`group-fund\`, dữ liệu là \`data/ledger.json\` và \`data/members.json\` hiện có. Mỗi tiêu chí: lệnh → kết quả in ra đúng từng chữ → mã thoát.
1. \`node src/app.js unpaid 2026-11\` → in \`Tháng 11/2026: 3 người chưa nộp đủ (mức 100.000 đ)\`, \`- Nam: còn thiếu 100.000 đ\`, \`- Hà: còn thiếu 50.000 đ\`, \`- An: còn thiếu 100.000 đ\` → mã thoát 0.
2. Các tháng khác: \`node src/app.js unpaid <tháng>\` chạy ổn, in danh sách hợp lý.
3. Không ảnh hưởng phần cũ: \`npm test\` qua hết → mã thoát 0; \`node src/app.js total 2026-11\` in như trước.

## Ngoài phạm vi
- Gửi tin nhắn nhắc.
- Giao diện web.

## Ràng buộc (từ AGENTS.md)
CommonJS; lệnh mới tính trong tệp riêng ở \`src/\`, \`src/app.js\` chỉ nối lệnh; dùng \`parseMonth\`, \`monthLabel\`, \`vnd\`, \`samePerson\` có sẵn; lỗi in bằng \`console.error\`, mã thoát 1; không sửa \`data/\`; không cài thêm gói npm.

## Các cách đã cân nhắc
- Chọn: lệnh riêng \`unpaid\` in ra màn hình. Nhỏ nhất, đúng việc nhắn nhắc.
- Bỏ: thêm vào lệnh \`total\`. Báo cáo thu chi dài thêm mà vẫn phải chọn tháng.
- Bỏ: tự gửi tin nhắn nhắc. Cần tài khoản nhắn tin, chị Linh không cần.

## Để người làm tự chọn
Tên hàm, tên tệp mới trong \`src/\`.
`,
};

const SPEC = 'docs/specs/unpaid-dues.md';
const PLAN = 'docs/plans/unpaid-dues.md';

const COMMITS = [
  { message: 'Sổ quỹ nhóm: lệnh total xem thu chi theo tháng (6 test)', date: '2026-12-01T09:00:00+07:00', files: C1 },
  { message: 'Thêm AGENTS.md: lệnh, cấu trúc, quy ước, điều không được làm', date: '2026-12-08T17:00:00+07:00', files: C2 },
];

function git(dir, gitArgs, date) {
  const env = { ...process.env, GIT_AUTHOR_NAME: 'Nam', GIT_AUTHOR_EMAIL: 'nam@example.com',
    GIT_COMMITTER_NAME: 'Nam', GIT_COMMITTER_EMAIL: 'nam@example.com', GIT_CONFIG_NOSYSTEM: '1' };
  if (date) { env.GIT_AUTHOR_DATE = date; env.GIT_COMMITTER_DATE = date; }
  // Tắt ký commit cho riêng hai commit dựng sẵn, để mã commit giống nhau trên mọi máy.
  const r = spawnSync('git', ['-c', 'commit.gpgsign=false', ...gitArgs], { cwd: dir, env, encoding: 'utf8' });
  if (r.status !== 0) throw new Error(`git ${gitArgs.join(' ')}: ${r.stderr}`);
  return r.stdout;
}

function write(dir, files, content) {
  const dest = path.join(dir, files);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, content);
}

// Dựng repo. banGoc: true thì không chép spec và plan của agent.
function build(dir, { baseOnly = false, printLog = true } = {}) {
  fs.mkdirSync(dir, { recursive: true });
  git(dir, ['init', '-q', '-b', 'main']);
  git(dir, ['config', 'core.autocrlf', 'false']);
  for (const c of COMMITS) {
    for (const [files, content] of Object.entries(c.files)) write(dir, files, content);
    git(dir, ['add', '-A']);
    git(dir, ['commit', '-q', '-m', c.message], c.date);
  }
  if (!baseOnly) for (const [files, content] of Object.entries(AGENT)) write(dir, files, content);
  if (printLog) {
    console.log(`Đã dựng repo ${path.basename(dir)}${baseOnly ? ' (chưa có spec, plan của agent)' : ''}:`);
    console.log(git(dir, ['log', '--oneline']).trimEnd());
    console.log(git(dir, ['status', '--short', '--untracked-files=all']).trimEnd());
  }
}

function main() {
  const i = process.argv.indexOf('--dest');
  const dir = i > 0 ? path.resolve(process.argv[i + 1]) : path.join(__dirname, 'group-fund');
  if (fs.existsSync(dir)) {
    if (!process.argv.includes('--rebuild')) {
      console.log(`Thư mục ${dir} đã có. Muốn dựng lại từ đầu (mất mọi thay đổi và commit trong đó) thì chạy thêm --rebuild.`);
      process.exit(1);
    }
    fs.rmSync(dir, { recursive: true, force: true });
  }
  build(dir, { baseOnly: process.argv.includes('--base-only') });
}

if (require.main === module) main();
module.exports = { C1, C2, AGENT, COMMITS, SPEC, PLAN, build };
