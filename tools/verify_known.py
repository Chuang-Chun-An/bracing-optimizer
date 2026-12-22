"""Read docs/KNOWN_FAILING_TESTS.md into machine-usable known failures and skips.

The Markdown file stays the single source of truth. Rules (see the
add-local-verification-entrypoint design, D3):

* In a ``## 1.`` section, a table whose header has a ``測試`` column and a
  ``判定`` column lists still-failing tests: the backticked first cell is the
  full test id, the ``判定`` cell is ``失敗`` or ``偶發``. A table in ``## 1.``
  with a ``測試`` column but no ``判定`` column is a format error. Bullet lists
  (for example resolved items) are never read.
* In ``## 2.`` and ``## 3.`` sections, a table whose header has ``模組`` and
  ``跳過數`` columns lists known skips per module. Counts for the same module in
  different tables are added; a repeat inside one table is a format error.

Any row that cannot be read raises ``KnownListError``; nothing is skipped.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

VERDICT_FAILING = "失敗"
VERDICT_FLAKY = "偶發"
_VALID_VERDICTS = frozenset({VERDICT_FAILING, VERDICT_FLAKY})

_TEST_HEADER = "測試"
_VERDICT_HEADER = "判定"
_MODULE_HEADER = "模組"
_SKIP_COUNT_HEADER = "跳過數"
_FAILING_SECTIONS = frozenset({"1"})
_SKIP_SECTIONS = frozenset({"2", "3"})

_SECTION_RE = re.compile(r"^##\s+(\d+)\.")
_BACKTICK_RE = re.compile(r"^`([^`]+)`$")
_MODULE_NAME_RE = re.compile(r"^[A-Za-z_]\w*$")
_TEST_ID_RE = re.compile(r"^[A-Za-z_]\w*(\.[A-Za-z_]\w*){2,}$")
_SEPARATOR_RE = re.compile(r"^\|?\s*:?-{3,}")


class KnownListError(ValueError):
    """The known-failure list is missing or cannot be read without guessing."""


@dataclass
class KnownList:
    failing: dict[str, str] = field(default_factory=dict)  # test id -> verdict
    skips: dict[str, int] = field(default_factory=dict)  # module -> known skip count

    @property
    def flaky(self) -> set[str]:
        return {test_id for test_id, verdict in self.failing.items() if verdict == VERDICT_FLAKY}


def _cells(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _unquote(cell: str, line_no: int, what: str) -> str:
    match = _BACKTICK_RE.match(cell)
    if not match:
        raise KnownListError(f"第 {line_no} 行：{what}必須以 backtick 包住，實際為「{cell}」")
    return match.group(1)


def parse_known_list(text: str) -> KnownList:
    """Parse the Markdown text; raise KnownListError on any unreadable row."""
    known = KnownList()
    lines = text.splitlines()
    section = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        section_match = _SECTION_RE.match(line)
        if section_match:
            section = section_match.group(1)
            index += 1
            continue
        if not line.strip().startswith("|"):
            index += 1
            continue
        # A table starts here: header, separator, rows until a non-table line.
        header = _cells(line)
        table_start = index + 1
        index += 1
        if index < len(lines) and _SEPARATOR_RE.match(lines[index].strip()):
            index += 1
        rows: list[tuple[int, list[str]]] = []
        while index < len(lines) and lines[index].strip().startswith("|"):
            rows.append((index + 1, _cells(lines[index])))
            index += 1
        if section in _FAILING_SECTIONS and _TEST_HEADER in header:
            _read_failing_table(known, header, rows, table_start)
        elif section in _SKIP_SECTIONS and _MODULE_HEADER in header and _SKIP_COUNT_HEADER in header:
            _read_skip_table(known, header, rows)
    return known


def _read_failing_table(known: KnownList, header: list[str], rows: list[tuple[int, list[str]]], line_no: int) -> None:
    if _VERDICT_HEADER not in header:
        raise KnownListError(f"第 {line_no} 行：已知失敗表格缺少「{_VERDICT_HEADER}」欄")
    test_col = header.index(_TEST_HEADER)
    verdict_col = header.index(_VERDICT_HEADER)
    for row_no, cells in rows:
        if len(cells) <= max(test_col, verdict_col):
            raise KnownListError(f"第 {row_no} 行：欄位數不足")
        test_id = _unquote(cells[test_col], row_no, "測試完整名稱")
        if not _TEST_ID_RE.match(test_id):
            raise KnownListError(f"第 {row_no} 行：「{test_id}」不是 模組.類別.方法 形式的測試完整名稱")
        verdict = cells[verdict_col]
        if verdict not in _VALID_VERDICTS:
            raise KnownListError(f"第 {row_no} 行：判定必須是「失敗」或「偶發」，實際為「{verdict}」")
        if test_id in known.failing:
            raise KnownListError(f"第 {row_no} 行：「{test_id}」重複出現")
        known.failing[test_id] = verdict


def _read_skip_table(known: KnownList, header: list[str], rows: list[tuple[int, list[str]]]) -> None:
    module_col = header.index(_MODULE_HEADER)
    count_col = header.index(_SKIP_COUNT_HEADER)
    seen: set[str] = set()
    for row_no, cells in rows:
        if len(cells) <= max(module_col, count_col):
            raise KnownListError(f"第 {row_no} 行：欄位數不足")
        module = _unquote(cells[module_col], row_no, "模組名稱")
        if not _MODULE_NAME_RE.match(module):
            raise KnownListError(f"第 {row_no} 行：「{module}」不是合法的模組名稱")
        if module in seen:
            raise KnownListError(f"第 {row_no} 行：模組「{module}」在同一表格重複出現")
        seen.add(module)
        try:
            count = int(cells[count_col])
        except ValueError:
            raise KnownListError(f"第 {row_no} 行：跳過數「{cells[count_col]}」不是整數") from None
        if count < 0:
            raise KnownListError(f"第 {row_no} 行：跳過數不得為負數")
        known.skips[module] = known.skips.get(module, 0) + count


def load_known_list(path: Path) -> KnownList:
    """Read and parse the list file; a missing file is a KnownListError."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise KnownListError(f"無法讀取已知失敗清單 {path}：{exc}") from exc
    return parse_known_list(text)
