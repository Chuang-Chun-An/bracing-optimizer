"""Apply the reviewed elevation delta and audit preservation before archive."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / "openspec/changes/add-dxf-elevation-display-filter"
if not CHANGE.exists():
    CHANGE = ROOT / "openspec/changes/archive/2026-10-19-add-dxf-elevation-display-filter"
MAIN = ROOT / "openspec/specs/dxf-review-layer-visibility/spec.md"
DELTA = CHANGE / "specs/dxf-review-layer-visibility/spec.md"
FOLDER = Path(__file__).parent
BACKUP = FOLDER / "archive-before"


def blocks(text):
    matches = list(re.finditer(r"^### Requirement: (.+)$", text, re.M))
    return {match[1]: text[match.start():matches[index + 1].start()
            if index + 1 < len(matches) else len(text)].strip()
            for index, match in enumerate(matches)}


delta = DELTA.read_text(encoding="utf8")
added_section = delta.split("## ADDED Requirements\n", 1)[1].split("## MODIFIED Requirements", 1)[0]
modified_section = delta.split("## MODIFIED Requirements\n", 1)[1]
added, modified = blocks(added_section), blocks(modified_section)
assert len(added) == 6 and len(modified) == 1
tasks = (CHANGE / "tasks.md").read_text(encoding="utf8")
markers = re.findall(r"^- \[([^\]]*)\]", tasks, re.M)
assert len(markers) == 20 and all(marker.strip().lower() == "x" for marker in markers)

if "--verify-only" not in sys.argv:
    BACKUP.mkdir(exist_ok=True)
    for path in (MAIN, ROOT / "docs/DEVELOPMENT_HISTORY.md"):
        target = BACKUP / path.relative_to(ROOT)
        assert not target.exists(), f"Preserve existing backup: {target}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    tracked = [*CHANGE.rglob("*"), ROOT / "dxf_import/dialog.py",
        ROOT / "dxf_import/preview_visibility.py", ROOT / "dxf_import/preview.py",
        ROOT / "tests/test_dxf_preview_visibility.py",
        ROOT / "tests/test_dxf_preview_elevation_filter.py",
        ROOT / "tests/test_dxf_preview_elevation_gui.py",
        ROOT / "docs/ARCHITECTURE.md", ROOT / "docs/WORKFLOW.md"]
    manifest = {str(path.relative_to(ROOT)).replace("\\", "/"):
                hashlib.sha256(path.read_bytes()).hexdigest() for path in tracked if path.is_file()}
    (FOLDER / "archive-before.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    current = MAIN.read_text(encoding="utf8")
    old = blocks(current)
    assert all(name not in old for name in added)
    for name, replacement in modified.items():
        assert name in old
        scenarios = lambda text: set(re.findall(r"^#### Scenario: (.+)$", text, re.M))
        assert scenarios(old[name]) <= scenarios(replacement)
        current = current.replace(old[name], replacement, 1)
    current = current.rstrip() + "\n\n" + "\n\n".join(added.values()) + "\n"
    previous = "- **P0 現在必讀／必讀**：「顯示控制提供單行摘要與分組展開」、「摘要反映顯示項目的開關狀態」、「角色可批次顯示或隱藏」；先理解單行入口、九個顯示項目摘要及批次操作。"
    navigation = "- **P0 現在必讀／必讀（3 項）**：「高程以實際值單選篩選圖面」、「高程顯示不得改變任何清單或工程狀態」、「顯示控制提供單行摘要與分組展開」；先理解高程單選、清單不變及既有顯示入口。"
    assert previous in current
    current = current.replace(previous, navigation, 1)
    anchor = "- **P1 實作前閱讀／必讀**："
    addition = "高程顯示涉及「高程篩選須保留參考內容並組合既有顯示資格」、「工程來源須使用可追溯的高程顯示投影」、「跨高程定位只暫時顯示目前對象」、「高程切換與更新須保持互動及生命週期一致」；修改角色控制時另讀「摘要反映顯示項目的開關狀態」、「角色可批次顯示或隱藏」。"
    current = current.replace(anchor, anchor + addition, 1)
    MAIN.write_text(current, encoding="utf8")

before = (BACKUP / MAIN.relative_to(ROOT)).read_text(encoding="utf8")
after = MAIN.read_text(encoding="utf8")
original, merged = blocks(before), blocks(after)
for name, text in added.items():
    assert merged[name] == text
for name, text in modified.items():
    assert merged[name] == text
for name, text in original.items():
    if name not in modified:
        assert merged[name] == text, f"Unrelated requirement modified: {name}"
assert len(merged) == len(original) + 6
assert after.count("## Requirements\n") == 1
assert not re.search(r"^## (?:ADDED|MODIFIED|REMOVED|RENAMED) Requirements", after, re.M)
assert before.split("## Purpose\n", 1)[1].split("## Requirements", 1)[0] == after.split("## Purpose\n", 1)[1].split("## Requirements", 1)[0]
report = {"capability": "dxf-review-layer-visibility", "added": len(added),
    "modified": len(modified), "delta_scenarios": len(re.findall(r"^#### Scenario:", delta, re.M)),
    "unchanged_requirements_preserved": len(original) - len(modified),
    "requirements_after": len(merged), "all_delta_blocks_match": True,
    "purpose_preserved": True, "tasks_complete": len(markers)}
(FOLDER / "archive-sync-verification.json").write_text(json.dumps(report, indent=2), encoding="utf8")
print(json.dumps(report, indent=2))
