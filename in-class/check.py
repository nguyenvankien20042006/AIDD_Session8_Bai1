"""Bài tổng hợp tại lớp Session 08 (AIDD) - tự kiểm bài làm.

Chạy trong thư mục bài:   python check.py                 (kiểm thư mục starter)
Kiểm thư mục ở chỗ khác:  python check.py duong/dan/starter
Thư mục được kiểm chứa repo group-fund (spec và plan các bạn đã sửa và commit).
Cần Python 3.10 trở lên và git trong PATH. Script chỉ đọc, không chạy mã của repo.
"""
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
STARTER_DIR = HERE / "starter"

# Hai commit có sẵn của Nam (tác giả và ngày giờ cố định nên mã commit cố định).
COMMIT_1 = "9fc2d8f"
COMMIT_2 = "0bc47f2"
SPEC = "docs/specs/unpaid-dues.md"
PLAN = "docs/plans/unpaid-dues.md"
SPEC_SECTIONS = ["User story", "Tiêu chí chấp nhận", "Ngoài phạm vi"]
VAGUE_SPEC = ["chạy ổn", "thấy ổn", "các tháng khác", "<tháng>", "hợp lý", "thấy đúng", "chạy được", "bình thường"]
VAGUE_PLAN = [r"\bổn\b", r"thấy đúng", r"hợp lý", r"chạy được", r"danh sách người chưa nộp\b", r"như mong đợi"]
BIG_TASK_WORDS = ["mọi trường hợp", "cả tính năng", "toàn bộ tính năng", "tất cả trường hợp", "tất cả các trường hợp"]


def nfc(s):
    return unicodedata.normalize("NFC", s) if isinstance(s, str) else s


def lower(s):
    return nfc(s or "").lower()


def run(command, cwd, time_limit=90, extra_env=None):
    """Chạy lệnh (danh sách), trả về (mã thoát, stdout + stderr). Quá giờ thì dừng cả cây tiến trình."""
    env = dict(os.environ, NO_COLOR="1", FORCE_COLOR="0", PYTHONIOENCODING="utf-8", **(extra_env or {}))
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    try:
        p = subprocess.Popen(command, cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, **kw)
    except (FileNotFoundError, OSError) as e:
        return -2, str(e)
    try:
        out, _ = p.communicate(timeout=time_limit)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return -1, "Hết thời gian chờ."
    return p.returncode, nfc((out or b"").decode("utf-8", errors="replace").replace("\r", ""))


def git(repo, *args):
    return run(["git", "-c", "core.quotepath=false", *args], repo)


def read_file(p):
    try:
        return nfc(Path(p).read_text(encoding="utf-8-sig")).replace("\r\n", "\n")
    except (FileNotFoundError, IsADirectoryError, UnicodeDecodeError, PermissionError, NotADirectoryError):
        return None


def split_sections(source):
    """Tách tệp markdown theo tiêu đề ##. Trả về (dict tên -> nội dung, danh sách tên theo thứ tự)."""
    section, order, name = {}, [], None
    for line in (source or "").split("\n"):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            name = m.group(1).strip()
            order.append(name)
            section.setdefault(name, "")
        elif name is not None:
            section[name] += line + "\n"
    return section, order


def in_backticks(s):
    return re.findall(r"`([^`\n]*)`", s or "")


def split_command(command):
    command = command.replace("\\", "/")
    command = re.split(r"\s*(?:;|&&)\s*echo\b", command)[0]
    try:
        tok = shlex.split(command)
    except ValueError:
        tok = command.split()
    return [t[2:] if t.startswith("./") else t for t in tok]


def is_command(s):
    tok = split_command(s)
    return bool(tok) and tok[0] in ("node", "npm", "git")


def is_unpaid_cmd(tok):
    return tok[:3] == ["node", "src/app.js", "unpaid"]


def exit_code(text):
    m = re.search(r"mã thoát\D{0,10}?(\d+)", lower(text))
    return int(m.group(1)) if m else None


class CheckRun:
    def __init__(self, title, closing_line="Mọi mục đều đạt. Giảng viên còn chấm thêm bằng một bộ kiểm tra không công bố."):
        self.rows = []
        self.closing_line = closing_line
        print(title)

    def add_check(self, name, passed, detail=""):
        self.rows.append((name, bool(passed)))
        print(f"  {'Đạt     ' if passed else 'Chưa đạt'}  {name}")
        if not passed and detail:
            for line in detail.splitlines():
                print(f"            {line}")
        return bool(passed)

    def group(self, name):
        print(name)

    def conclude(self):
        passed = sum(1 for _, d in self.rows if d)
        print(f"Kết quả: {passed}/{len(self.rows)} mục đạt.")
        if passed == len(self.rows) and self.closing_line:
            print(self.closing_line)
        return 0 if passed == len(self.rows) else 1


# ---------- Dữ liệu thật của repo (đọc từ commit của Nam, không phụ thuộc bản làm) ----------

def parse_month(text):
    m = re.fullmatch(r"(\d{4})-(\d{2})", str(text).strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        return None
    return f"{m.group(1)}-{m.group(2)}"


class Ledger:
    def __init__(self, repo):
        _, ledger = git(repo, "show", f"{COMMIT_2}:data/ledger.json")
        _, member = git(repo, "show", f"{COMMIT_2}:data/members.json")
        self.entries = json.loads(ledger)
        self.members = json.loads(member)

    def kind(self, tok):
        """Loại tiêu chí theo đối số của lệnh unpaid."""
        if len(tok) < 4:
            return "missing_month"
        key = parse_month(tok[3])
        if key is None:
            return "invalid_format"
        payments = [k for k in self.entries if k["date"].startswith(key + "-") and k["amount"] > 0]
        if not payments:
            return "no_payments"
        return "some_owing" if self.still_owing(key) else "all_paid"

    def still_owing(self, key):
        cleaned = lambda s: nfc(s).strip().lower()
        out = []
        for member in self.members:
            if not member["active"]:
                continue
            paid = sum(k["amount"] for k in self.entries
                     if k["date"].startswith(key + "-") and k["amount"] > 0 and cleaned(k["name"]) == cleaned(member["name"]))
            if paid < 100000:
                out.append(member["name"])
        return out


# ---------- Đọc spec ----------

def parse_criteria(content):
    """Mỗi dòng đánh số (1. hoặc 1)) là một tiêu chí; dòng tiếp theo không đánh số, không trống thì nối vào."""
    rows, cur = [], None
    for line in (content or "").split("\n"):
        m = re.match(r"^\s*(\d+)[.)]\s+(.*)$", line)
        if m:
            cur = {"number": int(m.group(1)), "text": m.group(2).strip()}
            rows.append(cur)
        elif not line.strip():
            cur = None
        elif cur is not None:
            cur["text"] += " " + line.strip()
    for criteria in rows:
        spans = in_backticks(criteria["text"])
        criteria["commands"] = [split_command(s) for s in spans if is_command(s)]
        criteria["unpaid_cmds"] = [t for t in criteria["commands"] if is_unpaid_cmd(t)]
        criteria["expected_lines"] = []
        if len(criteria["unpaid_cmds"]) == 1:
            i = next(i for i, s in enumerate(spans) if is_command(s) and is_unpaid_cmd(split_command(s)))
            criteria["expected_lines"] = [nfc(s).strip() for s in spans[i + 1:] if not is_command(s)]
        criteria["exit_code"] = exit_code(criteria["text"])
    return rows


# ---------- Đọc plan ----------

RUN_LINE = re.compile(r"^\s*(?:[-*]\s*)?Run\s*:\s*`([^`]+)`", re.I)
END_LINE = re.compile(r"^\s*(?:-\s*\[[ xX]\]|#{2,4}\s|\*\*Step\b)")


def parse_expected(region):
    """vung: các dòng sau một dòng Run. Trả về dict: co (có chữ Expected), ra (các dòng in), ma_thoat, chu."""
    i = next((k for k, d in enumerate(region) if re.search(r"\bexpected\b", d, re.I)), None)
    if i is None:
        return {"present": False, "expected_lines": [], "exit_code": None, "text": ""}
    part = region[i:]
    text = "\n".join(part)
    out, in_block, has_block = [], False, False
    for d in part:
        if d.strip().startswith("```"):
            in_block = not in_block
            has_block = True
            continue
        if in_block:
            out.append(nfc(d).strip())
    if has_block:
        out = [d for d in out if d and not re.fullmatch(r"mã thoát\D{0,10}\d+", lower(d))]
    else:
        head = re.split(r"\bexpected\b[^:]*:", part[0], maxsplit=1, flags=re.I)
        expected_lines = [head[-1]] + part[1:]
        out = [nfc(s).strip() for d in expected_lines for s in in_backticks(d)]
    return {"present": True, "expected_lines": out, "exit_code": exit_code(text), "text": text}


def parse_plan(source):
    """Tách plan thành các task. Mỗi task: so, ten, chu, tep [(loại, đường dẫn)], run [dict]."""
    tasks, cur = [], None
    for line in (source or "").split("\n"):
        m = re.match(r"^###\s+Task\s+(\d+)\s*[:.\-]?\s*(.*)$", line)
        if m:
            cur = {"number": int(m.group(1)), "title": m.group(2).strip(), "lines": []}
            tasks.append(cur)
        elif re.match(r"^##\s", line):
            cur = None
        elif cur is not None:
            cur["lines"].append(line)
    for t in tasks:
        t["text"] = "\n".join(t["lines"])
        t["files"] = [(m.group(1).lower(), m.group(2).replace("\\", "/").lstrip("./"))
                    for m in re.finditer(r"^\s*-\s*(Create|Modify|Test)\s*:\s*`([^`]+)`", t["text"], re.M | re.I)]
        t["runs"] = []
        line = t["lines"]
        for k, d in enumerate(line):
            m = RUN_LINE.match(d)
            if not m:
                continue
            region = []
            for d2 in line[k + 1:]:
                if RUN_LINE.match(d2) or END_LINE.match(d2):
                    break
                region.append(d2)
            expected_info = parse_expected(region)
            expected_info["command"] = m.group(1).strip()
            expected_info["tokens"] = split_command(m.group(1))
            t["runs"].append(expected_info)
    return tasks


# ---------- Repo ----------

def check_repo(k, repo):
    k.group("Repo group-fund (hai commit của Nam còn nguyên; spec commit trước, plan commit sau)")
    code, top = git(repo, "rev-parse", "--show-toplevel")
    if not k.add_check("group-fund là một repo git", code == 0 and Path(top.strip()).resolve() == Path(repo).resolve(),
                 f"Không thấy repo git ở {repo}."):
        return False
    _, log = git(repo, "log", "--reverse", "--format=%h")
    hashes = [d.strip() for d in log.splitlines() if d.strip()]
    if not k.add_check("Hai commit đầu của Nam còn nguyên", hashes[:2] == [COMMIT_1, COMMIT_2],
                 "git log --oneline --reverse hiện tại bắt đầu bằng: " + ", ".join(hashes[:3])):
        return True
    _, new_commits = git(repo, "rev-list", "--reverse", f"{COMMIT_2}..HEAD")
    new_commits = [d.strip() for d in new_commits.splitlines() if d.strip()]
    files_per_commit = []
    for c in new_commits:
        _, out = git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--root", c)
        files_per_commit.append({d.strip() for d in out.splitlines() if d.strip()})
    k.add_check("Commit mới đầu tiên chỉ chứa tệp spec (spec duyệt xong mới lập plan)", bool(new_commits) and files_per_commit[0] == {SPEC},
          "Chưa có commit mới nào sau commit của Nam." if not new_commits else
          "Commit mới đầu tiên chứa: " + (", ".join(sorted(files_per_commit[0])) or "(không tệp nào)"))
    plan_index = next((i for i, s in enumerate(files_per_commit) if PLAN in s), None)
    k.add_check("Plan được commit trong một commit sau commit spec", plan_index is not None and plan_index >= 1,
          "Chưa commit tệp plan." if plan_index is None else "Plan nằm chung commit đầu tiên với spec.")
    _, swap = git(repo, "diff", "--name-only", COMMIT_2, "HEAD")
    swap = {d.strip() for d in swap.splitlines() if d.strip()}
    _, st = git(repo, "status", "--porcelain", "--untracked-files=all")
    st = [d for d in st.splitlines() if d.strip()]
    outside = sorted(swap - {SPEC, PLAN})
    k.add_check("Chỉ đổi hai tệp spec và plan (không sửa mã, dữ liệu, AGENTS.md); không còn thay đổi chưa commit",
          not outside and not st,
          ("Tệp khác bị đổi: " + ", ".join(outside) + ". ") * bool(outside) +
          ("Còn thay đổi chưa commit: " + ", ".join(d[3:] for d in st[:4])) * bool(st))
    return True


# ---------- Spec ----------

def check_spec(k, repo, ledger):
    k.group(f"Spec ({SPEC})")
    source = read_file(Path(repo, SPEC))
    k.add_check("Có tệp spec ở đúng đường dẫn, lưu UTF-8", source is not None, f"Không mở được {Path(repo, SPEC)}.")
    source = source or ""
    section, order = split_sections(source)
    body = lambda p: section.get(p, "").strip()
    has = [t for t in order if t in SPEC_SECTIONS]
    story = lower(body("User story"))
    k.add_check("Có ba mục User story, Tiêu chí chấp nhận, Ngoài phạm vi (tiêu đề ##), có nội dung; user story dạng Là ..., muốn ..., để ...",
          has == SPEC_SECTIONS and all(body(p) for p in SPEC_SECTIONS) and bool(re.search(r"\blà\b.*\bmuốn\b.*\bđể\b", story, re.S)),
          "Mục đang có: " + (", ".join(order) or "(không có)"))
    criteria = parse_criteria(body("Tiêu chí chấp nhận"))
    missing = [str(t["number"]) for t in criteria if not t["commands"] or t["exit_code"] is None]
    too_many = [str(t["number"]) for t in criteria if len(t["unpaid_cmds"]) > 1 or (len(t["unpaid_cmds"]) == 1 and not t["expected_lines"])]
    k.add_check("Mỗi tiêu chí có lệnh (node, npm hoặc git) trong dấu ` và mã thoát; tiêu chí có lệnh unpaid chỉ có một lệnh đó, "
          "theo sau là các dòng in ra trong dấu `",
          bool(criteria) and not missing and not too_many,
          "Chưa có tiêu chí đánh số nào." if not criteria else
          ("Thiếu lệnh hoặc mã thoát ở tiêu chí: " + ", ".join(missing) + ". ") * bool(missing) +
          ("Tiêu chí có hai lệnh unpaid hoặc không có dòng in ra: " + ", ".join(too_many)) * bool(too_many))
    vague = [f"{t['number']} ({c})" for t in criteria for c in VAGUE_SPEC if c in lower(t["text"])]
    k.add_check("Không tiêu chí nào mơ hồ (mỗi tiêu chí so được với kết quả, không có kiểu \"chạy ổn\", \"các tháng khác\")",
          bool(criteria) and not vague, "Còn: " + ", ".join(vague[:4]))

    by_kind = {}
    for t in criteria:
        if len(t["unpaid_cmds"]) == 1:
            by_kind.setdefault(ledger.kind(t["unpaid_cmds"][0]), []).append(t)
    remaining = by_kind.get("some_owing", [])
    wrong_names = []
    for t in remaining:
        name = [re.match(r"^-\s*([^:]+?)\s*:", d).group(1) for d in t["expected_lines"] if re.match(r"^-\s*([^:]+?)\s*:", d)]
        key = parse_month(t["unpaid_cmds"][0][3])
        if sorted(name) != sorted(ledger.still_owing(key)) or t["exit_code"] != 0:
            wrong_names.append(f"tiêu chí {t['number']} in tên: {', '.join(name) or '(không có)'}")
    k.add_check("Tiêu chí của tháng có người còn thiếu (tháng 11/2026 trong sổ): in đúng những người đang trong nhóm còn thiếu, mã thoát 0",
          bool(remaining) and not wrong_names,
          "Chưa có tiêu chí unpaid cho tháng có người còn thiếu." if not remaining else
          "; ".join(wrong_names) + ". Đối chiếu từng người với data/ và các quyết định trong nhật ký brainstorm.")
    for kind, name, code in (("all_paid", "tháng mọi người đã nộp đủ", 0), ("no_payments", "tháng chưa có khoản nộp nào trong sổ", 0),
                          ("invalid_format", "tháng gõ sai dạng", 1), ("missing_month", "thiếu tháng (không gõ tháng)", 1)):
        rows = by_kind.get(kind, [])
        k.add_check(f"Có tiêu chí trường hợp biên: {name}, mã thoát {code}", any(t["exit_code"] == code for t in rows),
              f"Chưa có tiêu chí unpaid nào thuộc trường hợp này." if not rows else
              f"Mã thoát đang ghi: {', '.join('(chưa ghi)' if t['exit_code'] is None else str(t['exit_code']) for t in rows)}.")
    old = [t for t in criteria if any(x[:2] == ["npm", "test"] for x in t["commands"])
          and any(x[:3] == ["node", "src/app.js", "total"] for x in t["commands"])]
    k.add_check("Có tiêu chí phần cũ không đổi: `npm test` và lệnh `node src/app.js total ...`", bool(old), "")
    scope_text = lower(body("Ngoài phạm vi"))
    scope_lines = [d for d in body("Ngoài phạm vi").split("\n") if re.match(r"^\s*[-*]\s+\S", d)]
    missing_scope = [x for x, ok in (("gửi tin nhắn", "nhắn" in scope_text), ("ghi, sửa sổ quỹ", "sổ" in scope_text or "data/" in scope_text),
                                 ("tiền nộp dư sang tháng sau", "dư" in scope_text)) if not ok]
    k.add_check("Ngoài phạm vi có ít nhất ba dòng, nêu đủ: gửi tin nhắn, ghi hay sửa sổ quỹ, chuyển tiền nộp dư sang tháng sau",
          len(scope_lines) >= 3 and not missing_scope,
          f"Đang có {len(scope_lines)} dòng." + (" Còn thiếu: " + ", ".join(missing_scope) if missing_scope else ""))
    return criteria


# ---------- Plan ----------

def check_plan(k, repo):
    k.group(f"Plan ({PLAN})")
    source = read_file(Path(repo, PLAN))
    k.add_check("Có tệp plan ở đúng đường dẫn, lưu UTF-8, dòng Spec trỏ tới tệp spec", source is not None and SPEC in source,
          f"Không mở được {Path(repo, PLAN)}." if source is None else f"Plan chưa nêu {SPEC}.")
    tasks = parse_plan(source or "")
    k.add_check("Có ít nhất ba task, tiêu đề ### Task 1:, ### Task 2:, ... đánh số liên tiếp",
          len(tasks) >= 3 and [t["number"] for t in tasks] == list(range(1, len(tasks) + 1)),
          "Các task đang có: " + (", ".join(str(t["number"]) for t in tasks) or "(không có)"))
    without_run = [str(t["number"]) for t in tasks if not t["runs"]]
    without_expected = [f"{t['number']} ({r['command'][:40]})" for t in tasks for r in t["runs"] if not r["present"] or not (r["expected_lines"] or r["text"].strip())]
    bad_commands = [f"{t['number']} ({r['command'][:40]})" for t in tasks for r in t["runs"] if not r["tokens"] or r["tokens"][0] not in ("node", "npm", "git")]
    k.add_check("Mỗi task có cách kiểm tra: dòng Run: với lệnh node, npm hoặc git trong dấu `, ngay sau là Expected:",
          bool(tasks) and not without_run and not without_expected and not bad_commands,
          ("Task chưa có Run: " + ", ".join(without_run) + ". ") * bool(without_run) +
          ("Run thiếu Expected: " + ", ".join(without_expected[:3]) + ". ") * bool(without_expected) +
          ("Run không phải lệnh node, npm, git: " + ", ".join(bad_commands[:3])) * bool(bad_commands))
    vague = []
    for t in tasks:
        for r in t["runs"]:
            text = lower(r["text"])
            hits = [p for p in VAGUE_PLAN if re.search(p, text)]
            if hits or (is_unpaid_cmd(r["tokens"]) and (not r["expected_lines"] or r["exit_code"] is None)):
                vague.append(f"task {t['number']}: {r['command'][:40]}")
    k.add_check("Expected so được với kết quả: mỗi Run lệnh unpaid có dòng in ra đúng từng chữ (dấu ` hoặc khối mã) và mã thoát; "
          "không có kiểu \"thấy ổn\"",
          bool(tasks) and any(is_unpaid_cmd(r["tokens"]) for t in tasks for r in t["runs"]) and not vague,
          "Chưa có Run nào chạy lệnh unpaid." if not any(is_unpaid_cmd(r["tokens"]) for t in tasks for r in t["runs"])
          else "Còn: " + "; ".join(vague[:4]))
    created = [i for i, t in enumerate(tasks) for kind, p in t["files"]
           if kind == "create" and p.startswith("src/") and p.endswith(".js")]
    app_edits = [i for i, t in enumerate(tasks) for kind, p in t["files"] if kind == "modify" and p == "src/app.js"]
    k.add_check("Thứ tự phụ thuộc: tệp mới trong src/ (phần tính toán, theo AGENTS.md) được tạo ở task đứng trước hoặc cùng task đầu tiên sửa src/app.js",
          bool(created) and bool(app_edits) and min(created) <= min(app_edits),
          "Chưa có dòng Create: `src/...js` trong mục Files." if not created else
          "Chưa có dòng Modify: `src/app.js`." if not app_edits else
          f"Task {tasks[min(app_edits)]['number']} sửa src/app.js để gọi hàm mà task {tasks[min(created)]['number']} mới tạo.")
    to = [str(t["number"]) for t in tasks if any(c in lower(t["title"]) for c in BIG_TASK_WORDS)]
    unpaid_runs = [t for t in tasks if any(is_unpaid_cmd(r["tokens"]) for r in t["runs"])]
    k.add_check("Không task nào làm cả tính năng: không có task kiểu \"xử lý mọi trường hợp\"; lệnh unpaid được kiểm ở ít nhất hai task",
          bool(tasks) and not to and len(unpaid_runs) >= 2,
          ("Task " + ", ".join(to) + " ôm mọi trường hợp. ") * bool(to) + f"Số task có Run lệnh unpaid: {len(unpaid_runs)}.")
    k.add_check("Có Run kiểm lệnh unpaid báo lỗi (mã thoát 1)",
          any(is_unpaid_cmd(r["tokens"]) and r["exit_code"] == 1 for t in tasks for r in t["runs"]), "")
    text = lower(source)
    k.add_check("Plan không có bước commit (AGENTS.md: agent không tự commit)",
          bool(source) and "git commit" not in text and not re.search(r"step\s*\d+\s*:\s*\**\s*commit", text),
          "Còn bước commit hoặc lệnh git commit trong plan.")
    return tasks


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    from shutil import which
    if not which("git"):
        print("Không thấy git trong PATH. Cài git rồi chạy lại.")
        return 2
    work_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else STARTER_DIR
    repo = work_dir / "group-fund"
    if not repo.is_dir():
        print(f"Không thấy thư mục {repo}.")
        return 2
    k = CheckRun(f"Bài tổng hợp tại lớp Session 08 - kiểm {work_dir}")
    if not check_repo(k, repo):
        return k.conclude()
    try:
        ledger = Ledger(repo)
    except (ValueError, KeyError):
        print("Không đọc được data/ từ commit của Nam; dựng lại repo bằng node setup-repo.js --rebuild.")
        return 2
    check_spec(k, repo, ledger)
    check_plan(k, repo)
    return k.conclude()


if __name__ == "__main__":
    sys.exit(main())
