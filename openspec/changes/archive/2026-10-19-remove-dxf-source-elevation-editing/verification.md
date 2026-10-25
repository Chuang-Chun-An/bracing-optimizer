# 實作驗證：remove-dxf-source-elevation-editing

## 閱讀導航

- **P0 現在必讀**：本文件「驗證結果」「驗證範圍與限制」，確認功能及測試狀態。
- **P1 實作前閱讀**：[proposal.md](proposal.md)「主要流程」；[design.md](design.md) D1～D4；[tasks.md](tasks.md) 的完成紀錄與重跑命令。
- **P2 需要時再讀**：「Scenario 對照」及 `tmp/remove_dxf_source_elevation_editing/` 的測試日誌；未修改的 Solver／材料規格可先跳過。

## 驗證結果

| 面向 | 結果 |
| --- | --- |
| Completeness | 11／11 tasks；3 項現行 requirement 已覆蓋，1 項舊 requirement 明確由新規則取代 |
| Correctness | 兩份 delta 的 14 個 Scenario 均有實作／回歸對照 |
| Coherence | D1～D4 均沿既有 Dialog → Workflow → 高程 state 邊界實作 |
| 問題分級 | CRITICAL 0、WARNING 0、SUGGESTION 0；可進入封存流程 |

高程視窗及工程資料的來源 picker 已移除。`dxf_import/review_workflow.py::set_member_elevation` 在數值解析前驗證同一 staged state 中目標唯一且非 catalogue-only；原 `elevation_source_options` helper 已無 production 用途並移除。`member_elevations.py`、來源辨識／隔離與保存 schema 未因本案修改。

## 測試證據

日誌位於 repository 的 `tmp/remove_dxf_source_elevation_editing/`：

| 測試組合 | 結果與日誌 |
| --- | --- |
| 命令／來源／session-only focused tests | 50 項通過，`focused.log` |
| 四項新 Tk 操作／Y1A 驗收，加三項完整 Review 刷新 | 7 項通過，無略過，`gui_focused.log` |
| Preview 實際 Tk 回歸 | 9 項通過，無略過，`preview_gui.log` |
| 核心、設定、圍令分組、來源關係、投影、Main 高程及模組邊界 | `regression_final.log` 執行 232 項，其中 231 項通過、1 項仍使用舊來源命令的投影測試失敗；後續依新規格修訂該測試前置資料 |
| 修訂後完整 Preview 投影模組 | 22 項通過，`preview_filter_final.log`；包含上述失敗案例及其餘 21 項 |

最終涵蓋 232 項回歸及 16 項實際 Tk 測試，共 248 個不同案例，均已通過。50 項 focused tests 及 Preview 補測中重複的案例不另加總。先前沙箱的 Tcl 資源限制、測試模組搜尋路徑錯誤及其略過案例，均已用明確 Tcl/Tk 路徑與 `PYTHONPATH=tests` 實際重跑，未以略過代替驗證。

Y1A 以 `assets/sample_dxf/Y1A擋土支撐簡化版.dxf` 及內建分類驗收：16 支斜撐仍對應 32 筆內部來源；每支一筆 LINE、一筆 LWPOLYLINE；B5 的 `CF856`／`CF85A` 共用修改後高程；其他構件值、歷史組值與來源綁定保持。四組批次覆蓋與舊版分離構件的保存／續作也有實測。

## Scenario 對照

| Delta Scenario | 實作或測試證據 |
| --- | --- |
| 初次與再次開啟相同 | `test_dxf_elevation_editing_gui::test_open_cancel_and_reopen_preserve_state_with_catalogue_sources`；原 four-group draft 測試 |
| 只使用一組圍令 | `test_member_elevation_workflows::test_every_open_is_unchecked_history_is_only_display_and_absent_groups_disabled` |
| 有整合來源仍只提供四組批次設定 | 新 Tk 的 open／cancel 與 batch tests 實查控制項及狀態 |
| Review 個別角撐與托梁 | `test_dxf_member_elevations` 五類命令與 paired Beam 個別修改回歸 |
| 完成後只編輯正式三類 | `test_member_elevation_workflows` 的 Main／Review presentation 回歸；本案不修改 Main 入口 |
| 無 replay key 構件顯示當次有效限制 | `test_all_five_keyless_roles_are_session_only_and_cannot_be_exported`；`test_dxf_session_only_import` |
| 個別欄位固定修改整合後構件 | 新 Tk 的 selection test 及 Y1A B5 驗收；canonical evidence 共值與磁碟 round-trip |
| 來源識別碼不能繞過構件編輯邊界 | `test_source_and_missing_targets_are_rejected_before_parsing_without_mutation`；新 Tk 的殘留來源 context 拒絕測試 |
| 重新選取與無效草稿不串改目標 | 新 Tk 的選取切換、非法／空白／同值提交；原 stale／fingerprint 測試 |
| 同組來源在不同高程完全重疊 | `test_legacy_separated_sources_restore_before_final_dedup`；其他平面端點證據測試 |
| 初次整合只對整合後構件設定高程 | 新 Tk Y1A 驗收；兩處 UI 來源選項移除；來源命令拒絕 |
| 圍令跨組在相同高程仍分開 | `test_dxf_waler_level_groups::test_fully_overlapping_groups_preserved_with_engineering_blocker` |
| 其他構件不新增圖層隔離保證 | `layer_roles.py`、`importer.py`、`recognition.py` 未作本案修改；Y1A 保持原合法整合 |
| 舊來源高程及已分離構件可續作 | legacy serialized fixture 的真實磁碟恢復、canonical round-trip、已獨立來源不重併、完整 Review 刷新及 Preview 續作回歸 |

## 驗證範圍與限制

已更新 `docs/ARCHITECTURE.md` 的高程命令邊界與來源責任，以及 `docs/WORKFLOW.md` 的操作及恢復說明。驗證未跳過任何上述功能；本次執行相關回歸，未宣稱執行整個 repository 測試或封裝成品驗收。

工作樹原本已有其他變更，測試期間亦有其他 UI 修改；本案保留它們，包括高程按鈕狀態標記與另一構件清單 change。以修改前的局部副本對照確認，本案只修改兩處來源 UI、命令目標驗證、相關測試、兩份長期文件及本 change 紀錄。未執行 Git 提交、主規格同步、資料遷移或封存。已知未解決事項：無。
