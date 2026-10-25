# 實作驗證：support-schema3-project-loading

## 閱讀導航

- **P0 現在必讀（2 項）**：「驗證摘要」與「已知邊界」，判斷完成度及支援範圍。
- **P1 實作前閱讀**：「Requirement 對照」「設計一致性」「驗證命令與證據」；詳盡行為仍以兩份 delta 為準。
- **P2 需要時再讀**：[fixtures 來源](../../../../tests/fixtures/schema3_projects/README.md)、[design.md](design.md) D1～D7；可跳過 Solver 搜尋實作。

## 驗證摘要

| 面向 | 狀態 |
|---|---|
| Completeness | 21／21 任務完成 |
| Correctness | 8／8 delta Requirements 有實作及 focused 證據 |
| Coherence | 沿用 D1～D7；無 Domain／Solver 規則改動 |
| Focused regression | 235 tests，0 failures、0 errors、0 skipped |
| schema 3 最終測試 | 27 tests 通過；包含兩份原 DXF Project snapshot 載入 |
| Full regression | 2867 tests／167 modules，0 failures、0 errors、1 skipped；總案例數與標準 discovery 相同 |
| OpenSpec | `openspec validate support-schema3-project-loading --strict --no-interactive` 通過 |

完整回歸及實作驗證已完成。2026-10-25 依使用者指示同步兩份主規格並封存；5 條 MODIFIED、3 條 ADDED 共 56 個 scenarios 已逐條比對，20 條未涉及的原需求完整保留。59／59 主規格及本 change 嚴格驗證通過；封存位置為本目錄。

## Requirement 對照

| Requirement | 實作位置 | 行為／測試證據 |
|---|---|---|
| 以版本上限與現行結構共同判斷是否可載入 | `ProjectSerializer.prepare_for_load()`、`schema3_project_adapter.adapt_schema3_project()` | 只有整數 3 轉換；非法／未來／其他舊結構仍拒絕；完整較新內容可讀；`Schema3InputTests`、`test_only_explicit_integer_three_enables_migration`、原 `ProjectSchemaCompatibilityTests` |
| 成功儲存一律寫入現行版本 | 原 `ProjectService.build_project_payload()`／`DxfAssetManager.save_project()` | schema 3→5→5 保留 plan／batch ID、選用／衝突、時間及 metadata 缺省；`test_save_and_save_as_preserve_history_conflicts_time_and_original`、兩個保存／DXF rollback 案例 |
| 拒絕時提供可行的下一步並保留目前狀態 | preparation 錯誤包裝、adapter 位置資訊、service 在 inspect 前 hydrate | 壞 scalar／owner／重複 result ID／非有限值拒絕；conversion／hydrate 失敗不 inspect；`test_bad_scalar_joints_unknown_owner_or_duplicate_id_reject`、`test_invalid_data_and_hydration_failure_precede_dxf_inspection`、原 Project state transactions |
| schema 3 舊成果須完整轉入現行成果歷史 | `_support_plan()`、`_original_item()`、`_adapt_results()` 及既有 `import_legacy_items()` | 全部排列／候選、score／breakdown、原整案時間、manual／unknown、兩層 visibility、多重勾選衝突保留；零／多 Jack、700 mm Jack、工程 context 過時可讀；`Schema3ResultTests`、save round-trip 及實際輸出測試 |
| schema 3 缺少新 metadata 須維持原相容語意 | adapter 原值傳遞、既有 metadata validators／`ProjectDataModel` | 缺高程不補零、缺設計設定保留 legacy、既有輔助條件與 Project／DXF snapshot 保留，非法 metadata 拒絕；`Schema3ServiceTests` 的缺省／原 DXF／新計算 gate 案例 |
| Project input 必須符合現行 table contract | frozen 原版欄位集合、canonical 再驗證 | 只在 schema 3 邊界轉換；原版缺欄／未知欄／混合新舊拒絕，canonical 設定不覆蓋；`Schema3InputTests`、原 persistence／required-joints 測試 |
| 必要位置的新 row 預設與已存檔拒絕必須分開 | 舊版 adapter 呼叫空槽 factory，其他 ingress 未改 | 三槽不共享、schema 4／5 缺欄仍拒絕、runtime 新 row 行為沿用；輸入 focused 與原 ingress 回歸 |
| schema 3 輸入須按明定舊語意轉換 | `SCHEMA3_TABLE_COLUMNS`、adapter row 轉換 | 原 target 4→count 1／[4]，保留共同欄位；完整新式 count 2／[2,2]／outside 槽位保留；重畫投影不改 rows；輸入 focused 與 preview／export 證據 |

## 設計一致性

- **D1／D2**：純 Application adapter 凍結 `c95d333` contract；Infrastructure 只委派 preparation 及完整驗證；沒有將舊欄位塞進 canonical contract，也沒有在 UI／Solver 中補值。
- **D3**：原 scalar 在載入邊界以原 pieces／原 pile snapshot 核對並轉為現行幾何；不把 schema 3 假造為具有完整新式檢核的 schema 4。既有 legacy import 提供唯一選用／多選衝突。原計算資訊作歷史來源，不新增另一份排列或舊 verdict 展示歷程。
- **D4／D5**：同一 prepared payload 經 canonical validate、hydrate 與 Main 採用；在 DXF repair 前完成所有 model staging。缺新 metadata 沿原語意，存在的非法 metadata 不降級。
- **D6**：現行版本仍為 5；Save／Save As、備份與 rollback 原邊界不改，沒有新增強制另存／成功確認對話。
- **D7**：兩份 Git 原實檔以 gzip 無損保存，解壓後驗 SHA-256；有成果案例實際執行固定 Git 版本 serializer 產生，不是新版改標 3。重產 script 同 fixture 保存並記錄來源。

## 驗證命令與證據

- 初始失敗：`tmp/schema3_project_loading/baseline-tests.log`，原版 row／scalar 入口拒絕，保留原始證據。
- 新功能：`.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_schema3_project_loading.py -v`；另有原 DXF 大型快照載入檢查。
- Focused／boundary／輸出：`.\.venv\Scripts\python.exe -B tmp/schema3_project_loading/run_checks.py`；`focused.json`／`focused.log` 記錄 235 個通過案例。
- 完整回歸：`run_full_parallel.py` 對全部 `tests/test_*.py` 執行相同 unittest discovery，斷言無遺漏巢狀模組；4 個獨立程序工作槽，GUI 模組同一序列工作槽。每模組保存 return code／完整 log，最後彙整到 `full_parallel.json`。原單一序列執行已中止，不能把其未完成 log 當完整成功證據。
- Excel 實檔用 openpyxl 重開、DXF 實檔用 ezdxf 重開並檢查狀態圖層；模型／材料排列／原時間在輸出前後相等。搜尋與工程 evaluator mock 被呼叫即失敗。
- ProjectService 既有 32 tests、persistence 既有 45 tests 已獨立通過；focused suite 再涵蓋 history、state transactions、metadata、boundary 與輸出旁路。
- 完整回歸發現既有 CAD 測試要求不合法 schema 3 row 沿用原錯誤 stage。已修正 preparation 保留 `PROJECT_SCHEMA_UNREADABLE_STAGE`，並在 detail 附 schema 3／欄位位置；沒有修改既有 assertion。`cad-initial-failure.log` 保留失敗證據，`cad-final.log` 的 49 tests 與 `schema3-final.log` 的 27 tests 修正後全通過。
- 分組回歸只重用已完整成功且測試檔未變動的 module log；中止、未完成或失敗的模組不當成成功。最終彙整核對標準 unittest discovery 的總案例數。
- GUI 初次執行遇到測試環境找不到 Tcl/Tk library，不能將這些 skip 當成通過。使用本機 Python 既有 Tcl/Tk library 的 workspace 暫存副本，僅在測試子程序設定相對 `TCL_LIBRARY`／`TK_LIBRARY` 後重跑受影響模組；未修改程式或全域環境設定。最終結果以實際執行 GUI 案例的 log 為準。

## 已知邊界

- 支援明確 schema 3 的已知原版 contract 及原本已可讀的完整較新表示；不新增 schema 1／2／missing 的舊結構 migration，不提供 schema 5→3 降版。
- 缺高程不妨礙開啟／保存，但新計算仍須補齊原工程 gate；舊布局不因缺值被清除或冒充已驗證。
- 兩份真實舊 Project 不含成果；成果案例依原 serializer 建立並明確標示為測試模型。未拿其他未提供的使用者舊成果檔宣稱驗證。
- schema 3 結構本身損壞仍整筆拒絕，不提供丟單筆後部分開案或原始資料回收區。

## 問題分級

- **CRITICAL**：無。
- **WARNING**：無新增失敗或規格／設計偏離；既有 1 個 DXF save-as 重現案例因缺少 `source_配置標註.dxf` fixture 而 skip，與原完整回歸紀錄一致，不是本次新增略過。
- **SUGGESTION**：無新增項目。

最終判定：全部可執行案例通過，8／8 Requirements 已對照，D1～D7 一致。完整模組 log 與最終彙整見 `tmp/schema3_project_loading/full_modules/`、`full_parallel.json`；初次錯誤分類失敗及修正後 49／27 tests 證據另保留。
