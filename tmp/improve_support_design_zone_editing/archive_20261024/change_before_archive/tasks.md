# 設計分區編輯改善實作任務

## 實作前閱讀（閱讀導航）

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要／範圍／前置關係」、[design.md](design.md)「決策對照」、[設定規格](specs/support-design-zone-settings/spec.md) 的自訂識別碼／來源清單接續／首次匯入三條；先確認驗收行為。
- **P1 實作前閱讀**：依下表讀即將開始的任務組，再讀現行程式及測試；以 schema 5／成果歷史流程為基準，D5 的完整比較及 proof 轉接屬必要實作。全部任務仍未執行，更新規劃不代表已實作。
- **P2 需要時再讀**：成果歷史 change 的設定交易／schema 5 保存／D8 取代對照；原分區的立即材料重驗、拆容器及 legacy 成果清除已被取代，不照舊實作。本次沒有改 Solver／DXF 辨識演算法，不需重讀全套文件。若涉及受保護 Solver 檔，先停止確認範圍並依 AGENTS.md 閱讀 SOLVER 及相關測試。

| 任務組 | 開始前閱讀的 proposal／design／spec |
|---|---|
| 1 | proposal「前置關係／不變事項」；design D1／D2／D5；spec 自訂識別碼的有效驗證／原 pending／真實修改／舊 worker 情境及「分區與型式必須有明確關係」 |
| 2 | proposal「主要流程」1～2／5；design D1／D2／D5；spec 自訂識別碼全部情境及「設定引用與刪除必須保持一致」 |
| 3 | proposal「主要流程」3～4；design D3；spec「左右清單搬移後必須接續來源清單操作」全部情境 |
| 4 | proposal「撞號／In Scope」；design D4／相容性；spec「首次匯入必須依附加或取代交接清冊」全部情境 |
| 5 | proposal「不變事項／Impact／前置關係」；design D5、「架構對齊／驗證策略」；本次全部五項 Requirements 及成果歷史最新交易／保存要求 |

## 1. 前置基準與純型式改號

- [x] 1.1 以 2026-10-24 查核的原分區 44/44（未 sync／archive）、成果歷史 50/50（已 sync／archive）、schema 5 固定實作基準；main 設定 capability 已有三條最新成果契約，尚缺本 delta 三個 MODIFIED 的原分區基準。驗證本 delta 保留未改行為，交易／換料／模式／保存沿目前主規格；區分未同步文件及真正缺少功能，不重做前置工作、不修改其他 change，也不把未 archive 當成不能實作的阻擋。
- [x] 1.2 在 `domain/support_design.py` 增加具型別的純改號操作，原子替換指定型式 id 及所有分區 form_id，保留順序、材料、其他型式、分區與相容 name。以 `test_support_design_settings.py` 測自訂文字／非 T 前綴、trim、區分大小寫、多區引用、未使用型式、同碼 no-op、空白／重複／未知舊碼拒絕且原物件不變。
- [x] 1.3 依 D5 在 `support_design_result_changes.py`／`history_input_changes.py` 共用 staged transaction 增加純型式改號完整等價判斷：一對一 id／form_id 變動以外的清冊、引用拓樸、rows 及完整工程語意必須相同；保留既有全域 `semantic_input`／proof／rule 版本。僅當原 proof 與 `validation_proof(before, history)` 一致時在同一交易重綁 after proof，不直接改 result_items；以 `test_history_input_changes.py`／`test_result_validation.py` 證明無 evaluator、無新批次、freshness 不再只因改碼變 pending。
- [x] 1.4 在 `test_support_design_editing.py`／`test_support_design_result_changes.py`／`test_result_validation.py` 覆蓋有效 passed／failed／incomplete 判定的原樣保留，含全部原因、驗證時間、原計算時間、plan IDs／排列／批次／勾選／來源／分數；另測原 pending、缺 proof、input／layout／selection／rule 過期不恢復綠燈。驗 `ensure_validation_fresh` 與刷新仍有效；真實換料、改派、引用邊變更及增刪型式等非純改號仍按最新契約 pending，不立即重驗／拆容器或寫 retained source。
- [x] 1.5 在 `test_support_design_runtime.py` 驗純改號提交 changed／dirty，但無新增 result effects、兩類 cache 保留、無驗證排程；改回原碼無其他差異為 no-op。另驗同次真實材料／工程變更依原全量 snapshot／cache 政策、過期設定 baseline 整筆拒絕，以及改號前驗證 worker 的 late outcome 不覆蓋轉接後正式 proof／判定。

## 2. 可編輯識別碼與全部型式顯示

- [x] 2.1 在共用 `support_design_settings_dialog.py` 將型式名稱 Entry／清單欄位改為可編輯識別碼，新增型式沿未占用建議碼且可覆寫，材料仍可留白；現有 name 僅保存相容值，新型式以有效建議 id 初始化。以 `test_support_design_settings_gui.py` 測不必填名稱、自訂碼及材料保存、清單不顯示名稱、舊 name 不被無故改寫。
- [x] 2.2 串接純改號與完整草稿 staging，成功時同步 forms key／current_form／全部引用／選單對照及選取；處理失焦、Enter、切型式、切頁與 refresh events 的驗證及重入。GUI 測重複／空白保留輸入、錯誤不部分改引用或提交，切換不忽略錯誤、修正後可繼續、取消仍能離開，事件迴圈無 callback exception。
- [x] 2.3 更新共用分區型式選單、寬度資訊、`main.py` 的 `_update_support_design_detail`／`_project_support_design_draft` 及 `dxf_import/dialog.py` 工程資訊的型式投影，統一顯示 id 與相關材料，移除獨立型式名稱文字；以 GUI／入口測試驗證三處含既有舊名稱資料皆不再顯示名稱、寬度／材料／引用分區仍正確。
- [x] 2.4 以 `test_support_design_entry_gui.py`／`test_dxf_review_design_zones.py` 驗 Main 與 Review 新增／多區引用改號、確定／取消／重開、Main 不改 completed Review、Review 不提前改 Project；Main 真實提交後目前驗證／cache 保留並顯示新碼。改回原碼為 no-op，錯誤／stale 保留正式 state；legacy 只保留入口／欄位分流，不恢復舊成果清除政策。

## 3. 左右清單接續選取與焦點

- [x] 3.1 在共用 Dialog 的雙向搬移流程記錄來源可見 keys 與明確所選集合，按第一個搬出位置推導後續／前一列，刷新後單選接續 key、捲動可見、恢復列焦點及鍵盤焦點，清目的選取；在 GUI 測試以真實 event loop 驗 S1→右接左 S2、S1→左接右 S2，assignment 只改本次明確選取者。
- [x] 3.2 將 `_selected_member` 及支撐詳細／寬度資訊跟隨來源接續列，來源空時清除文字、警告樣式與列焦點並將鍵盤焦點留來源；GUI 測無舊寬度、無目的選取事件覆蓋、接續列在大量列捲動後可見，不能只斷言 Treeview selection。
- [x] 3.3 在 `test_support_design_settings_gui.py` 補雙向中間／尾端、連續／不連續多選、搬空、搜尋後只可見列、無目前分區／無選取／欄位錯誤拒絕情境；驗搜尋與排序不變、普通搜尋／切區不自行接續搬移。調整既有第二次按箭頭無選取的測試，改為先明確清空 selection；保留只移一個雙路 lane、不帶 partner 及 Review 資格保障。

## 4. 附加匯入碰撞拒絕與相容往返

- [x] 4.1 在 `application/support_design_import.py` append staging 先檢查全部型式 ID 衝突，列出衝突並提示回 Review 改碼，在修改 staged rows／配置分區 mapping 前拒絕；型式碼未撞號原樣保留，zones 沿原 ID 配置，replace 不套 append 碰撞拒絕。在 `test_support_design_integration.py` 測同碼不同材料／同碼同材料皆拒絕、多個衝突皆列出、不同碼同材料不合併、分區 ID 撞號及保留本批其他分區 IDs。
- [x] 4.2 擴充 ProjectService／Review 整合測試：附加撞號整筆無 mutation、無正式 ID 消耗，Review 改號與引用成功接受後以新 revision／mapping 重試並成功；分區名稱重複、取消、失效 mapping／baseline 保護及取代同型式碼仍成功。成功 append fixtures 改用唯一型式碼，不能移除原清冊／人工與 CAD 支撐保留等 assertions。
- [x] 4.3 在 `test_support_design_roundtrip.py` 驗自訂識別碼／引用與相容 name 經 schema 5 Save／Save As／Open，以及 Review 暫停／保存／恢復完整往返；純改號轉接的有效判定／全部原因／時間／proof 重開仍有效，原 pending 仍 pending，Project／Review 獨立且載入不執行 evaluator／Solver。使用固定 schema 4 歷史改號 payload 驗既有 adapter 仍可讀、成功保存寫 schema 5，不以新匯入命令重造歷史 fixtures；保留成果歷史 v1／設定 v1、legacy 缺清冊與不寫新 retained source 的現行契約。

## 5. 整合驗證、文件與完成度

- [x] 5.1 各組 focused tests 通過後，一次執行 `tests.test_support_design_settings`、`tests.test_support_design_editing`、`tests.test_support_design_result_changes`、`tests.test_support_design_runtime`、`tests.test_support_design_settings_gui`、`tests.test_support_design_entry_gui`、`tests.test_support_design_integration`、`tests.test_support_design_roundtrip`、`tests.test_dxf_review_design_zones`、`tests.test_history_input_changes`、`tests.test_result_validation`；命令使用 `.\.venv\Scripts\python.exe -m unittest <上述 modules> -v`，保存實作後結果，不把 111 項修改前基準測試當作新功能通過證據。
- [x] 5.2 執行 `tests.test_application_domain_boundaries`、`tests.test_presentation_module_boundaries`、`tests.test_dxf_module_boundaries`；在可用的 Tcl/Tk 環境實際操作 Main／Review 自訂碼、多區引用、目前驗證保留、失敗修正、雙向連續搬移、搜尋／尾端／空清單與取消，記錄 keyboard focus／捲動／詳細資訊一致性及撞號重試。修改前有 21 項因 Tcl/Tk 初始化失敗略過，實作驗收須補真 GUI 證據或明確列未完成，不能以 skip／widget 存在代替流程驗收。
- [x] 5.3 功能通過後局部更新 `docs/DOMAIN.md` 型式識別、`docs/WORKFLOW.md` 自訂碼／有效驗證保留／接續選取／附加撞號，必要時調整 README 或 ARCHITECTURE 的驗證轉接說明；核對現行 schema 5／統一 pending 及缺清冊 legacy 契約，清楚區分「移除使用者名稱欄位」與「保留 v1 相容資料」。不改 Solver truth，不把舊材料重驗／拆容器寫回長期文件，也不提前寫為已完成。
- [x] 5.4 執行最終回歸 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` 及 `openspec validate improve-support-design-zone-editing --strict`；記錄通過數、失敗與 Tk／環境限制，不能刪測試、降低無關 assertions 或用前置已知失敗宣稱通過。
- [x] 5.5 使用 `openspec-verify-change` 對照 proposal scope、五項 Requirements、design D1～D5 與全部任務，確認自訂碼、proof／freshness／cache、全部顯示、焦點、撞號及 schema 5／舊檔證據完整；只包含相關修改。封存前另循 sync 流程，以 main 已成立成果歷史契約為基準補齊原分區缺少條款，與 main 同名者保留／合併較新政策，再套本次 delta 並嚴格驗證 main specs，不重複 ADDED 或以舊文覆蓋新文；本次不自動 sync／archive，回報缺少的證據或主規格相依。
