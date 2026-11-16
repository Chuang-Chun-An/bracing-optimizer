"""Synchronize the reviewed suspension delta and verify every operation."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / "openspec/changes/suspend-design-zone-preview-annotations"
MAIN = ROOT / "openspec/specs/design-zone-preview-annotations/spec.md"
delta = (CHANGE / "specs/design-zone-preview-annotations/spec.md").read_text(encoding="utf-8")
old = MAIN.read_text(encoding="utf-8")
added = delta.split("## ADDED Requirements\n", 1)[1].split("## REMOVED Requirements\n", 1)[0].strip()
removed = delta.split("## REMOVED Requirements\n", 1)[1]
titles = lambda value: re.findall(r"^### Requirement: (.+)$", value, re.M)
assert len(titles(added)) == 4
assert len(titles(removed)) == 7
assert titles(old) == titles(removed), "Unexpected main requirements; re-assess before merging"
(ROOT / "tmp/suspend-zone-annotations/main-spec-before-archive.md").write_text(old, encoding="utf-8")
intro = """# 設計分區預覽標註（目前暫停顯示）

## 閱讀導航

- **P0 現在必讀（3 項）**：S1「所有預覽與圖片暫停分區標註」、S2「視野不為分區標註額外留白」、S4「停用顯示保留正式資料與既有操作」。
- **P1 實作前閱讀**：S3「刷新與生命週期不得恢復標註」；接入、fit 與清理方案見 [design.md](../../changes/archive/2026-11-10-suspend-design-zone-preview-annotations/design.md) D1～D4。
- **P2 需要時再讀／可先跳過**：原分群、代表方向與排版算法見 [原設計](../../changes/archive/2026-11-07-add-design-zone-preview-annotations/design.md)，目前保留核心但停用接入；只有修改視窗生命週期時再讀 `main-preview-popout`，分區設定交易另見 `support-design-zone-settings`。Solver 搜尋與工程鄰接規格可先跳過。

## Purpose

定義目前暫停設計分區預覽標註的產品行為：DXF Review、Main 內嵌／獨立預覽及 PNG／JPEG 不產生自動區名、範圍線、端點短記號或專用留白，保留核心程式及正式分區設定、工程用途與既有操作；日後恢復顯示須另行確認需求。

以下全部為產品顯示契約與 Implementation Detail；不新增或修改 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。「分區標註」只指程式產生的分區名稱、範圍線與端點短記號，不包含來源圖面文字、構件編號、尺寸或成果標籤。

## Requirements

"""
MAIN.write_text(intro + added + "\n", encoding="utf-8")
current = MAIN.read_text(encoding="utf-8")
assert titles(current) == titles(added)
assert current.split("## Requirements\n", 1)[1].strip() == added
assert not set(titles(removed)) & set(titles(current))
assert not re.search(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements", current, re.M)
report = {
    "capability": "design-zone-preview-annotations",
    "added": titles(added), "removed": titles(removed),
    "scenarios": len(re.findall(r"^#### Scenario:", added, re.M)),
    "all_operations_match": True,
    "purpose_and_navigation": "Updated to current suspension behavior",
}
(ROOT / "tmp/suspend-zone-annotations/archive-sync-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
