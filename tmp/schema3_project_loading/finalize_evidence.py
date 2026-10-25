"""Close the implementation checklist only after complete successful evidence."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
root = Path("openspec/changes/support-schema3-project-loading")
summary = json.loads(Path("tmp/schema3_project_loading/full_parallel.json").read_text(encoding="utf-8"))
assert summary["successful"] and not summary["failures"] and not summary["errors"], summary
assert summary["modules"] == len(list(Path("tests").glob("test_*.py")))
expected = unittest.defaultTestLoader.discover("tests").countTestCases()
assert summary["tests"] == expected, (summary["tests"], expected)
assert all(row["successful"] for row in summary["results"])
assert summary["skipped"] == 1, summary["skipped"]

path = root / "verification.md"
text = path.read_text(encoding="utf-8")
text = text.replace("19／21 任務完成；完整回歸及本驗證收尾中", "21／21 任務完成")
text = text.replace("分組執行全部 167 個 unittest discovery 模組，GUI 維持序列；執行中",
    f"{summary['tests']} tests／{summary['modules']} modules，0 failures、0 errors、{summary['skipped']} skipped；總案例數與標準 discovery 相同")
text = text.replace("完整回歸結束前，本紀錄不宣稱可封存。主規格尚未同步，change 尚未 archive。",
    "完整回歸及實作驗證已完成，可依專案流程進行主規格同步與封存；本次未自動執行 sync／archive。")
text = text.replace("- **CRITICAL**：完整回歸與任務 6.4 收尾待完成；完成前不得封存。", "- **CRITICAL**：無。")
text = text.replace("- **WARNING**：目前 focused 未發現規格／設計偏離；完整回歸結果待彙整。",
    "- **WARNING**：無新增失敗或規格／設計偏離；既有 1 個 DXF save-as 重現案例因缺少 `source_配置標註.dxf` fixture 而 skip，與原完整回歸紀錄一致，不是本次新增略過。")
text += ("\n最終判定：全部可執行案例通過，8／8 Requirements 已對照，D1～D7 一致。"
         "完整模組 log 與最終彙整見 `tmp/schema3_project_loading/full_modules/`、`full_parallel.json`；"
         "初次錯誤分類失敗及修正後 49／27 tests 證據另保留。\n")
path.write_text(text, encoding="utf-8")
path = root / "tasks.md"
text = path.read_text(encoding="utf-8")
for identifier in ("6.2", "6.4"):
    assert f"- [ ] {identifier} " in text
    text = text.replace(f"- [ ] {identifier} ", f"- [x] {identifier} ")
assert "- [ ]" not in text
path.write_text(text, encoding="utf-8")
print(json.dumps({"tasks": "21/21", "tests": expected, "modules": summary["modules"],
                  "failures": 0, "errors": 0, "skipped": summary["skipped"]}))
