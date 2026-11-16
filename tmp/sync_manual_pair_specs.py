"""Apply the two reviewed full requirement deltas, preserving other content."""
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1]
change = root / "openspec/changes/add-dxf-manual-double-support-pairing"


def blocks(text):
    return {match.group(1).strip(): match.group(0).strip() for match in re.finditer(
        r"(?ms)^### Requirement: (.+?)\n.*?(?=^### Requirement: |^## |\Z)", text)}


navigation = """## 閱讀導航

- **P0 現在必讀**：「Review 必須呈現狀態、原因與操作限制」「每支支撐最多只能有一組已設定雙路關係」「人工指定可略過自動找尋門檻但不得略過工程檢查」，確認四欄正式設定與人工選擇的工程邊界。
- **P1 實作前閱讀**：辨識調整讀「雙路幾何候選與正式工程資格必須分層」「Waler topology 必須產生可區分的候選狀態」及 deterministic 規則；設定操作讀搜尋小視窗、草稿原子套用與可逆移除；重建與保存讀 canonical lifecycle 及來源身分恢復。
- **P2 需要時再讀**：問題文案讀「雙路支撐警告必須使用可理解的中文定位資訊」；下游效果讀「暫定候選不得提前產生正式效果」與 [高程連接規格](../member-elevation-connections/spec.md)。可先跳過 Solver 搜尋、評分及與本次修改無關的幾何修補。

"""

prepared = []
for capability in ("dxf-double-support-recognition", "member-elevation-connections"):
    path = root / "openspec/specs" / capability / "spec.md"
    old = path.read_text(encoding="utf-8")
    delta = (change / "specs" / capability / "spec.md").read_text(encoding="utf-8")
    previous = blocks(old)
    new = old
    touched = set()
    for section in re.finditer(r"(?ms)^## (ADDED|MODIFIED) Requirements\s*\n(.*?)(?=^## |\Z)", delta):
        for title, body in blocks(section.group(2)).items():
            touched.add(title)
            if title in previous:
                old_scenarios = set(re.findall(r"(?m)^#### Scenario: (.+)$", previous[title]))
                new_scenarios = set(re.findall(r"(?m)^#### Scenario: (.+)$", body))
                assert not old_scenarios - new_scenarios, (capability, title)
                new = new.replace(previous[title], body, 1)
            else:
                assert section.group(1) == "ADDED", (capability, title)
                new = new.rstrip() + "\n\n" + body + "\n"
    if capability == "dxf-double-support-recognition":
        purpose = re.search(r"(?ms)^## Purpose\n.*?(?=^## |\Z)", old).group(0).strip()
        new = old.splitlines()[0] + "\n\n" + navigation + purpose + "\n\n" + new[new.index("## Requirements"):].strip() + "\n"
    current = blocks(new)
    assert all(current[title] == body for title, body in previous.items() if title not in touched)
    assert re.search(r"(?ms)^## Purpose\n.*?(?=^## |\Z)", old).group(0).strip() == re.search(
        r"(?ms)^## Purpose\n.*?(?=^## |\Z)", new).group(0).strip()
    assert not re.search(r"(?m)^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements", new)
    prepared.append((path, new, len(touched), len(current)))

for path, new, touched_count, requirement_count in prepared:
    path.write_text(new, encoding="utf-8", newline="\n")
    print(json.dumps({"path": str(path), "merged_requirements": touched_count,
                      "total_requirements": requirement_count,
                      "unmentioned_requirements_preserved": True,
                      "purpose_preserved": True}))
