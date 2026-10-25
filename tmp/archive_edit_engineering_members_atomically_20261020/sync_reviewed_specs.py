"""Apply the seven individually reviewed spec deltas and verify preservation."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / "openspec/changes/edit-engineering-members-atomically"
ARCHIVE = ROOT / "openspec/changes/archive/2026-10-20-edit-engineering-members-atomically"
WORK = Path(__file__).resolve().parent
CAPS = (
    "engineering-input-change-impact", "engineering-member-draft-editing",
    "main-project-validation", "main-window-project-controls",
    "support-jack-configuration", "support-required-joints",
    "unsaved-changes-navigation-guard",
)


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def blocks(text):
    starts = list(re.finditer(r"(?m)^### Requirement: (.+)$", text))
    found = {}
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(text)
        boundary = re.search(r"(?m)^## ", text[match.end():end])
        if boundary:
            end = match.end() + boundary.start()
        title = match.group(1).strip()
        assert title not in found, title
        found[title] = (match.start(), end, text[match.start():end])
    return found


def scenarios(text):
    return re.findall(r"(?m)^#### Scenario: (.+)$", text)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def targets():
    source = CHANGE if CHANGE.exists() else ARCHIVE
    return [(cap, source / "specs" / cap / "spec.md",
             ROOT / "openspec/specs" / cap / "spec.md") for cap in CAPS]


def prepared():
    changes = []
    for cap, delta_path, main_path in targets():
        delta = read(delta_path)
        delta_blocks = blocks(delta)
        original = read(main_path) if main_path.exists() else None
        if original is None:
            assert cap == "engineering-member-draft-editing"
            assert re.findall(r"(?m)^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", delta) == ["ADDED"]
            purpose = re.search(r"(?ms)^## Purpose\s*\n(.*?)(?=^## )", delta).group(1).strip()
            header = """# 工程構件整筆草稿與套用

## 閱讀導航

- **P0 現在必讀（3 項）**：「工程欄位必須共用單筆草稿」「套用必須驗證最終完整草稿」「整筆套用必須保留既有原子交易」。
- **P1 實作前閱讀**：子設定與表格、離開守衛及方向／ID 例外三項 Requirement；R1～R6 依本文件六項 Requirement 順序對應。交易影響見 [engineering-input-change-impact](../engineering-input-change-impact/spec.md)，驗證入口見 [main-project-validation](../main-project-validation/spec.md)。
- **P2 需要時再讀**：[原實作設計](../../changes/archive/2026-10-20-edit-engineering-members-atomically/design.md) D1～D5。可先跳過 Solver 搜尋／評分、DXF 辨識、匯出與未實作的錯誤標色提案。
- **規則分類**：Workflow／Implementation Detail；不新增 Engineering Hard Constraint、Solver Preference 或 Heuristic。

## Purpose

"""
            merged = header + purpose + "\n\n## Requirements\n\n"
            merged += "\n\n".join(value[2].strip() for value in delta_blocks.values()) + "\n"
        else:
            original_blocks = blocks(original)
            assert re.findall(r"(?m)^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", delta) == ["MODIFIED"]
            replacements = []
            for title, (_start, _end, replacement) in delta_blocks.items():
                assert title in original_blocks, (cap, title)
                start, end, old_block = original_blocks[title]
                # All surviving scenarios were reviewed in the unified diff.
                assert set(scenarios(old_block)) <= set(scenarios(replacement)), (cap, title, "missing scenario")
                replacements.append((start, end, replacement.strip() + "\n\n"))
            merged = original
            for start, end, replacement in sorted(replacements, reverse=True):
                merged = merged[:start] + replacement + merged[end:]
            merged_blocks = blocks(merged)
            for title, (_, _, old_block) in original_blocks.items():
                if title not in delta_blocks:
                    assert merged_blocks[title][2] == old_block, (cap, title, "unrelated block changed")
            assert merged[:next(iter(merged_blocks.values()))[0]] == original[:next(iter(original_blocks.values()))[0]]
        assert not re.search(r"(?m)^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements", merged)
        for title, (_, _, value) in delta_blocks.items():
            assert blocks(merged)[title][2].strip() == value.strip(), (cap, title)
        changes.append((cap, main_path, original, merged))
    return changes


mode = sys.argv[1]
if mode == "sync":
    plan = prepared()
    manifest = {}
    watch = [ROOT / "main.py", *ROOT.glob("bracing_optimizer/**/*.py"),
             *ROOT.glob("tests/**/*.py"), *ROOT.glob("assets/project_cases/*/project.json"),
             *ROOT.glob("openspec/changes/separate-member-and-project-validation/**/*"),
             *ROOT.glob("openspec/changes/highlight-engineering-input-errors/**/*")]
    manifest["unchanged"] = {str(p.relative_to(ROOT)): digest(p) for p in watch if p.is_file()}
    for cap, path, original, _merged in plan:
        backup = WORK / "baseline_specs" / cap / "spec.md"
        if original is not None:
            assert not backup.exists(), backup
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(path.read_bytes())
    (WORK / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    for cap, path, original, merged in plan:
        newline = "\r\n" if path.exists() and b"\r\n" in path.read_bytes() else "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(merged.replace("\n", newline).encode("utf-8"))
        print(cap, "created" if original is None else "merged")
elif mode == "verify":
    manifest = json.loads((WORK / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["unchanged"].items():
        assert digest(ROOT / relative) == expected, (relative, "changed outside archive scope")
    for cap, delta_path, main_path in targets():
        delta_blocks = blocks(read(delta_path))
        current = read(main_path)
        main_blocks = blocks(current)
        for title, (_, _, delta_block) in delta_blocks.items():
            assert main_blocks[title][2].strip() == delta_block.strip(), (cap, title, "not synced")
        backup = WORK / "baseline_specs" / cap / "spec.md"
        if backup.exists():
            original = read(backup)
            old_blocks = blocks(original)
            for title, (_, _, value) in old_blocks.items():
                assert title in main_blocks
                if title not in delta_blocks:
                    assert main_blocks[title][2] == value, (cap, title, "unrelated content changed")
            assert current[:next(iter(main_blocks.values()))[0]] == original[:next(iter(old_blocks.values()))[0]]
        assert not re.search(r"(?m)^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements", current)
        print(cap, "synced", len(delta_blocks), "requirements")
    print("UNRELATED_CONTENT_AND_PRODUCTION_TESTS_PROJECTS_OTHER_CHANGES_UNCHANGED")
else:
    raise SystemExit("expected sync or verify")
