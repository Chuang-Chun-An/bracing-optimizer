"""Apply and verify the two approved ADDED-only spec deltas for archiving."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / "openspec/changes/add-single-support-reoptimization"
MAIN = ROOT / "openspec/specs"
REPORT = Path(__file__).with_name("archive_spec_sync.json")


def requirements(text):
    matches = list(re.finditer(r"^### Requirement: (.+)$", text, re.M))
    return {
        match.group(1).strip(): text[
            match.start(): matches[index + 1].start() if index + 1 < len(matches) else len(text)
        ].strip()
        for index, match in enumerate(matches)
    }


def main():
    report = {}
    for capability in ("single-support-reoptimization", "support-adjacency"):
        delta = (CHANGE / "specs" / capability / "spec.md").read_text(encoding="utf-8")
        assert re.findall(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", delta, re.M) == ["ADDED"]
        additions = requirements(delta)
        path = MAIN / capability / "spec.md"
        original = path.read_text(encoding="utf-8") if path.exists() else None
        previous = requirements(original) if original else {}
        if original is None:
            assert capability == "single-support-reoptimization"
            merged = re.sub(r"^# .+$", "# single-support-reoptimization Specification", delta, count=1, flags=re.M)
            merged = merged.replace("## ADDED Requirements", "## Requirements", 1)
        else:
            assert not set(additions) & set(previous), "Refuse to overwrite an existing requirement"
            backup = Path(__file__).with_name("support_adjacency_before_archive_sync.md")
            assert not backup.exists(), "Keep the original sync baseline"
            backup.write_text(original, encoding="utf-8")
            nav = "- **P1 單支重算實作前閱讀**：最後三條「單支重算須在已勾集合尋找最近鄰支」「單支重算不得任意挑選多個已勾鄰支方案」「局部鄰支選擇與實體比較範圍必須分開」；操作與保存讀 [單支重算規格](../single-support-reoptimization/spec.md)。只處理整組求解或人工編輯時，可先跳過這三條。\n"
            assert "\n## Purpose\n" in original
            merged = original.replace("\n## Purpose\n", "\n" + nav + "\n## Purpose\n", 1)
            merged = merged.rstrip() + "\n\n" + delta.split("## ADDED Requirements", 1)[1].strip() + "\n"
        assert not re.search(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", merged, re.M)
        assert merged.count("## Requirements\n") == 1
        resulting = requirements(merged)
        for name, block in {**previous, **additions}.items():
            assert resulting[name] == block, f"Requirement differs: {name}"
        assert len(resulting) == len(previous) + len(additions)
        assert "## Purpose\n" in merged and "## 閱讀導航\n" in merged
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(merged, encoding="utf-8")
        assert path.read_text(encoding="utf-8") == merged
        report[capability] = {
            "added": len(additions),
            "existing_preserved": len(previous),
            "scenarios_added": len(re.findall(r"^#### Scenario:", delta, re.M)),
            "all_delta_blocks_match": True,
        }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    main()
