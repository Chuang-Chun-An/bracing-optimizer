"""Merge the reviewed visibility delta and assert preservation before archive."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "openspec/specs/dxf-review-layer-visibility/spec.md"
DELTA = ROOT / "openspec/changes/compact-dxf-preview-visibility/specs/dxf-review-layer-visibility/spec.md"


def requirements(text: str) -> dict[str, str]:
    return {
        match.group(1): match.group(0).rstrip()
        for match in re.finditer(
            r"^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## |\Z)",
            text,
            re.MULTILINE | re.DOTALL,
        )
    }


before = MAIN.read_text(encoding="utf-8")
delta = DELTA.read_text(encoding="utf-8")
existing = requirements(before)
added_text, modified_text = delta.split("## ADDED Requirements\n", 1)[1].split(
    "## MODIFIED Requirements\n", 1
)
added, modified = requirements(added_text), requirements(modified_text)
assert len(added) == 3 and len(modified) == 2
assert modified.keys() <= existing.keys()
for name, replacement in modified.items():
    old_scenarios = set(re.findall(r"^#### Scenario: (.+)$", existing[name], re.MULTILINE))
    new_scenarios = set(re.findall(r"^#### Scenario: (.+)$", replacement, re.MULTILINE))
    assert old_scenarios <= new_scenarios, name

merged = dict(existing)
merged.update(modified)
merged.update(added)
navigation = """## 閱讀導航

- **P0 現在必讀／必讀**：「顯示控制提供單行摘要與分組展開」、「摘要反映八種角色的開關狀態」、「角色可批次顯示或隱藏」；先理解單行入口、八角色摘要及批次操作。
- **P1 實作前閱讀／必讀**：「各構件角色可獨立顯示或隱藏」、「角色可見性只能作為既有顯示資格的額外篩選」、「工程構件與來源外框使用一致的角色篩選」、「隱藏內容不得保留圖面命中」、「顯示切換不得改變 Review 真相」及「顯示控制須維持既有 Preview 視窗工作區契約」；確認角色、互動、資料與視窗邊界。
- **P2 需要時再讀／條件式閱讀**：「選取與錯誤定位可保留最小聚焦提示」及「Candidate／temporary overlay 只保留既有工具語意」；修改 selection、focus、candidate、temporary overlay、error source hit index 或工具切換時必讀。「顯示偏好須向後相容」；修改 DXF Import 本機 UI state 或 Review 生命週期時必讀。
- **可先跳過**：DXF recognition、材料、Solver、Project apply、成果匯出與 persistence specs；本 capability 只定義 DXF Review Preview 的 Presentation 行為。

"""
title = before.split("## 閱讀導航", 1)[0]
purpose = before.split("## Purpose", 1)[1].split("## Requirements", 1)[0]
after = title + navigation + "## Purpose" + purpose + "## Requirements\n\n"
after += "\n\n".join(merged.values()) + "\n"
result = requirements(after)
assert len(result) == 12
assert "## ADDED Requirements" not in after and "## MODIFIED Requirements" not in after
assert after.split("## Purpose", 1)[1].split("## Requirements", 1)[0] == purpose
for name, block in existing.items():
    if name not in modified and name not in added:
        assert result[name] == block, name
for name, block in {**modified, **added}.items():
    assert result[name] == block, name
MAIN.write_text(after, encoding="utf-8", newline="\n")
assert requirements(MAIN.read_text(encoding="utf-8")) == result
print(json.dumps({"requirements": len(result), "added": list(added), "modified": list(modified), "unchanged_preserved": 7, "delta_scenarios": len(re.findall(r"^#### Scenario:", delta, re.MULTILINE))}, ensure_ascii=False))
