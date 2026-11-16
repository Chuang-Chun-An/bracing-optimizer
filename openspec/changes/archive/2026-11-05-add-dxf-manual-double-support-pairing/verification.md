# 實作驗證紀錄

## 閱讀導航

- **P0 現在必讀**：本檔「結論」「驗證結果」。
- **P1 實作前閱讀**：[proposal.md](proposal.md) 的範圍與 [design.md](design.md) D1～D7；本案已完成實作，此入口供後續修改使用。
- **P2 需要時再讀**：下方規格對照、[tasks.md](tasks.md)、兩份 delta specs 與測試原始碼；可先跳過完整測試日誌。

## 結論

2026-11-05 完成 `add-dxf-manual-double-support-pairing` 實作與驗證。27／27 任務完成，兩份 delta 共 13 個 Requirements、65 個 Scenarios 已依下表對照。Completeness、Correctness、Coherence 沒有待修的 critical 或 warning。

主清單是四欄正式設定；人工新增以兩個搜尋式 combobox 建立同一份外層草稿。人工定義、完整自動圖、當前有效關係分離；沒有人工接受旗標。Dialog 已移除舊接受切換及舊提交命令，Workflow 舊候選提交方法只保留為 compatibility adapter。

## 驗證結果

| 範圍 | 執行證據 | 結果 |
|---|---|---|
| 雙路、Review settings／workflow／confirmation／recovery、initial zoning、高程、問題投影與新測試 | `tmp/manual-pair-final-core.log` | 290 tests；0 failures／errors／skips |
| DXF／Application／Presentation boundary、adjacency geometry／phase2、Waler 接觸面／工程線重建、來源排除、Project persistence | `tmp/manual-pair-final-boundaries.log` | 239 tests；0 failures／errors／skips |
| 最後 review 新增來源指紋／orphan／mutation-result failure 檢查，並重跑受影響 settings、高程、recovery | `python -m unittest tests.test_dxf_manual_double_support tests.test_dxf_review_settings tests.test_dxf_elevation_relations tests.test_dxf_review_recovery.ReviewRecoveryPlannerTests -q` | 79 tests 通過；包含最新 37 項人工配對測試 |
| 原生 Tk 主／子視窗操作及字型縮放 | `python -m unittest tests.test_dxf_manual_double_support_ui -q` | 4 tests 通過 |
| OpenSpec planning contract | `openspec validate add-dxf-manual-double-support-pairing --strict` | 通過 |
| 修改檔案 whitespace | `git diff --check -- <本次受影響檔案>` | 通過 |

Tk 測試在 Windows 執行，逐級設定 100%／125%／150% 的 Tk 字型／DPI 比率，重新計算 named fonts 並確認實際行高增加；檢查兩層視窗、按鈕、列高及畫面尺寸。另使用 computer-use 目視檢查 150% 視窗。未變更 Windows 全域顯示設定或跨螢幕配置。沙箱 Tcl 無法載入，因此實際 Tk 測試透過已核准的本機執行完成。

核心及邊界兩批回歸之後的修改限於來源指紋 guard、orphan 測試、UI 舊命令清理、草稿 baseline 讀取、子視窗最小尺寸及在正式 swap 前產生 mutation result；相關 79 項與 Tk 4 項已補跑。

## 規格與實作對照

下表前 12 列對應雙路 delta，第 13 列對應高程 delta。保留的辨識／幾何邊界 Scenarios 同時使用既有 `test_double_support.py` 的案例驗證，不以 UI 測試取代工程規則測試。

| Requirement／Scenario 群組 | 實作入口 | 主要驗證 |
|---|---|---|
| 幾何候選與正式資格分層；完整候選圖 | `support_pairing.py` 的 detection／projection、`models.py` 的 formal predicate | 原辨識邊界；ambiguity 不占用；legacy true 不升格 |
| Waler topology 三種候選狀態 | 原 terminal qualification；人工 assessment 重驗 formal Waler 與來源證據 | pending／incompatible／authoritative facts；矛盾端點拒絕 |
| Review 狀態與操作限制 | `double_support_settings.py`、`dialog.py`、`validation.py` | 四欄；pending 不入設定；中文診斷；移除舊 toggle |
| 暫定／草稿無正式效果；共用下游契約 | projection → association → `to_project_rows()` → ProjectService | Column 兩 lane 自有站位；Beam 自有 crossing；單一 SharedLayoutGroup；兩份 rows；Zoning 原交接行為 |
| Canonical rebuild／失效保留與修復 | Workflow、elevation relations、candidate points、Waler contact／engineering-line repair | 工程線、接觸面、高程、排除／復原、來源 ID 重編；同定義恢復；invalid 阻擋完成 |
| Deterministic／一對多 ambiguity | 完整 raw graph 與正式投影分開 | 原排序／混合 competing edges 案例；合法人工指定後 partner 診斷為 info |
| 每支最多一組設定 | `double_support_occupation()`、草稿 final-set assessment | auto／manual／混合占用；失效 reservation；orphan；衝突無 winner |
| 既有支撐搜尋式小視窗 | Workflow 安全選項與 assessment；Editor 兩個 combobox | 非選項文字／相同支撐停用；已占用 ID 顯示 partner；重開 focus；取消不改正式資料 |
| 人工可略過自動門檻，不能略過工程檢查 | `assess_manual_double_support_pair()` 重用 Domain axis／高程 predicate | 1,280 mm；3°；5°／5 mm 等號與超界；來源、零軸線、高程、exact Waler pair 及反向軸線 |
| 草稿整批原子套用 | typed `DoubleSupportSettingsDraft`、Workflow 隔離 staging／swap | 先移除再新增；stale／fingerprint／pending-source guard；五個 failure hooks；snapshot／revision／確認不變 |
| 移除與人工重建可逆 | baseline-aware manual removal／auto=false adapter | committed 刪除留普通拒絕；新增即刪與移除再加回 no-op；同組人工重建；orphan 可移除 |
| v1 保存與安全恢復 | manual parser／serializer、Workflow serialization、recovery planner | 只保存完整 normalized 來源定義；無新 acceptance；unknown／malformed raw 保留；同 fingerprint 重驗；changed fingerprint 僅 requires_review；Completed／Pause Open／Save 不重算 rows |
| 輔助關聯與修補證據的權限 | 原高程／Beam／CornerBrace gates、共用正式 pair boundary | 高程差 1 mm 撤回效果；修復恢復；manual 只解 partner；原跨高程及輔助構件回歸 |

## Coherence 與範圍檢查

- Workflow 擁有人工定義與舊 auto compatibility；Editor 只持有 immutable draft／baseline。
- 純 operations 只讀 immutable context，不依賴 Workflow／Dialog；Tk import 邊界維持既有規則。
- 每次套用在隔離 state 完成 association、diagnostics、ReviewItems、確認及 mutation result，再換入 live state，成功只增一次 revision。
- malformed／unknown raw 不作有效設定，也不靜默遺失；既有 invalid manual 可保留編修其他設定。
- 保留 Project schema 5、Review version 2、正式 row shape、既有高程／Domain 5°／5 mm 比較政策及 Solver 規則。
- 更新的長期文件為 `docs/ARCHITECTURE.md` 與 `docs/WORKFLOW.md`。未修改 Domain／Solver 規則，未執行 sync 或 archive；保留工作樹中其他既有修改。
