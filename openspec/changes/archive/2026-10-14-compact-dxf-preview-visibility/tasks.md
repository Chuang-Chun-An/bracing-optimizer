# DXF 預覽顯示控制精簡實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」、「主要流程」、「In Scope／Out of Scope」與下表當前群組。
- **P1 實作前閱讀**：下表指定的 design Decision、delta spec Requirement 與對應程式／測試；每完成群組先執行 focused tests。
- **P2 需要時再讀**：[現行 spec](../../../specs/dxf-review-layer-visibility/spec.md) 的聚焦／工具 overlay／偏好保存條款，修改相關回呼時核對。
- **可先跳過**：Solver、材料、辨識、匯出及 Project schema 的其他 specs；本 change 不修改它們。

前一輪規劃修訂只修改 planning artifacts 並執行 strict validation，當時未實作或勾選下列任務。本輪已由使用者明確授權 apply；checkbox 記錄實作與驗證完成度，不以 planning validation 代替實作驗證。Sync／archive 仍未執行。

## 實作前閱讀

下表的 spec 均指 [delta spec](specs/dxf-review-layer-visibility/spec.md)，design 均指 [design.md](design.md)。

| 任務群組 | Proposal 段落 | Design Decision | Spec Requirement |
| --- | --- | --- | --- |
| 1 白箱證據與控制區 | 現況與目標、主要流程 | 白箱證據、inventory、D0、D1 | 分組展開的新 session／reset scenarios；各構件角色可獨立顯示或隱藏 |
| 2 摘要與生命週期 | 主要流程、不變事項 | D0、D2 | 摘要的 preference restore／legacy fallback scenarios；分組展開的同步／Resume scenarios |
| 3 批次操作 | 現況與目標、不變事項 | D3 | 角色可批次顯示或隱藏；現行 spec 的 eligibility、命中、Review 真相條款 |
| 4 焦點與鍵盤自動測試 | 不變事項、In Scope／Out of Scope | D4 固定順序與安全處理 | 工作區契約的移焦／None／destroyed／active tool／Escape scenarios |
| 5 整合與真實 Tk 驗證 | In Scope／Out of Scope、Impact | D0～D4、風險與取捨 | 全部 delta Requirements 與現行 spec 的保存、聚焦、overlay 契約 |

已完成本輪白箱檢查，證據在 design；後續實作只需重核相關最新片段，不另加廣泛 discovery 或架構重構。直接修改位置為 `dxf_import/dialog.py` 的 `__init__` UI state 區、`_build_preview_visibility_controls()`、`_on_preview_visibility_changed()`，主要測試在 `tests/test_dxf_preview_visibility.py`；生命週期入口已有 `tests/test_dxf_review_workflow.py` 的 Resume constructor 測試可精準延伸。`main.py`、Workflow、renderer 僅作只讀契約依據，不修改其正式生命週期或渲染架構。保留工作樹既有未提交修改。

## 1. 重核白箱證據並建立控制區

- [x] 1.1 重核 design D0 的具體入口：`main.py` `_run_dxf_review_dialog()`／`_relink_dxf()` 均新建 Dialog，`DXFImportDialog.__init__` 唯一安裝新 Workflow，`_pause()` destroy 舊視窗、`_continue_dxf_import()` 重新建構，即使 cache fingerprint 相同仍屬新 live session；以函式定位與既有 Resume constructor tests 確認沒有跨 session 重用，若證據改變先回報，不新增 reset 到 sync。
- [x] 1.2 重核 design 的全部正式 role-state 寫入點 inventory：偏好 load／sanitize／BooleanVar 初始化、checkbox 隱式寫入、auxiliary alias、所有 `.set()`／程式式更新與 test-only setup；新增批次入口歸類 3，其他正式程式式更新不得繞過 D2／D3 helper。以精準 `rg --no-ignore` 與對應程式讀取驗證無遺漏，排除舊 release 副本，勿將只讀 snapshot／保存 mirror 計作角色寫入。
- [x] 1.3 只在 `DXFImportDialog.__init__` 的 UI state 初始化區、首次 `_open_preview_window` 排程前初始化 `preview_visibility_expanded=False`，初次 body 未 mapped／文字為收合提示；不以 toggle 模擬 reset。新增 Presentation 測試驗證新 Dialog 為收合且角色／外框／摘要來源未被 reset，reset 本身不呼叫 visibility callback、hit invalidation、render、fit、dirty 或 save；既有初次 projection 仍可正常執行。
- [x] 1.4 替換 `dialog.py` 固定三排 LabelFrame，建立 header、分組 body、外框說明與批次按鈕；將 `preview_visibility_controls` 限定為 canonical visibility value controls registry。同步更新布局測試，精確驗證 key 僅 `('show_source', *PREVIEW_ROLE_ORDER)`、皆為綁定既有變數的九個 Checkbuttons，toggle／summary／batch／labels／separator／說明不登記；保留 geometry 與工程投影 assertions。完成後執行 visibility focused tests。

## 2. 統一摘要 boundary 與偏好／生命週期自動測試

- [x] 2.1 在 `dialog.py` 建立單一純摘要 helper，只以目前八個 BooleanVar 的完整 `_role_visibility_snapshot()` 推導「已顯示 N/8」，StringVar 非 truth；初始化先 sanitize 並一次建立／安裝全部八值、alias，再呼叫該 helper，不模擬八次 checkbox 或新增立即保存。新增偏好六角色開啟初次為 6/8、legacy `show_auxiliary=False` fallback 為 7/8、合法 auxiliary map 優先 legacy、缺失／無效 map fallback 的摘要測試。
- [x] 2.2 在單項 checkbox callback boundary 先刷新完整 snapshot 摘要，再投影一次；其他正式程式式寫入共用 D3 helper，不掛逐值 render trace。新增測試驗證單項 8/8→7/8、部分關閉 6/8、空角色仍計入、外框切換與 selection／focus／candidate／temporary overlay 改變不影響 N、canvas rebuild 不反寫角色；摘要不另存 count／集合。
- [x] 2.3 新增同一 Dialog iconify／deiconify、`_draw_preview()`、`_sync_review_workflow_state()`、selection sync 後 expanded 保留的自動測試；延伸既有 Pause／Resume constructor 測試，確認 Pause destroy 舊 Dialog，same-fingerprint cached／disk Resume 都經新 Dialog 建構且為收合、角色／外框依本機偏好恢復、摘要一致。驗證 `_save_ui_state()` payload 格式及 alias、geometry 不變，expanded／摘要不進入本機偏好或 Project／paused state；執行 visibility 與 Review workflow focused tests。

## 3. 實作角色批次顯示與隱藏

- [x] 3.1 新增單一批次 helper 並連接全開／全關，有差異時先寫完八個 BooleanVar，再經單項共用 boundary 從最終 snapshot 刷新摘要並投影一次；外框不動、不 invoke 八次 checkbox、不在寫值期間讓 UI 顯示中間狀態。新增 8/8／0/8、部分狀態全開／全關測試，確認 callback 只觀察最終 map，來源更新與 member render request 各一次。
- [x] 3.2 實作 batch no-op 快速返回：允許純摘要 helper 修正文字，不呼叫 visibility callback／source visibility update、不 invalidate hit index、不 request render，不改 viewport／外框／角色值、不保存。新增「已全關但 stale 摘要」及重複全開／全關測試，明確 assertion callback、invalidator、scheduler 與 save 全未被呼叫，摘要恢復正確。
- [x] 3.3 以批次按鈕回呼驗證原有 projection 契約，不改 renderer／hit implementation：全關不留下基礎命中、全開不復活排除來源、focus／candidate／temporary overlay 維持既有身分；比對 Review、問題、selection、工具、dirty、viewport 不變且無 fit。另測 batch callback 不立即保存，後續既有 `_save_ui_state()` 才寫入最終 role map／legacy mirror，外框不變。
- [x] 3.4 執行 visibility focused tests 與 `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_dxf_review_layout.py -v`；驗證新批次／no-op assertions 與既有工程投影測試通過後繼續，不降低 assertions。

## 4. 固定焦點操作順序與自動回歸

- [x] 4.1 依 D4 實作收合：focus_get → 判定 body 本身／descendant → 在 body 內則先 focus_set(toggle) → grid_remove(body) → expanded=False → 更新文字。新增 ordered-call 測試確認**移焦在隱藏前**；外部 focus 不呼叫 focus_set，None／destroyed／查詢或移焦失敗均安全，存活 body 仍收合且 state／text 正確。
- [x] 4.2 依 D4 實作展開：grid(body) 恢復原布局 → expanded=True → 更新文字，不自動移焦第一個角色。新增 mapped／unmapped、state／button text 一致性測試，驗證收合 children 不屬於可映射控制集合；不得僅靠 fake widget 宣稱真實 Tab traversal 通過。
- [x] 4.3 新增自動回歸，確認展開／收合前後 selection、active tool、工程 focus exception、viewport bounds 與 Review truth 不變；toggle 本身無 visibility callback／fit／render request，Canvas Configure 僅沿用既有 scheduler。檢查新控制區未綁 Escape、未加全域 Space／Return binding，Escape 仍走原 `_cancel_active_pick()`，單純 toggle 不取消 active tool。
- [x] 4.4 執行 visibility／Review settings／layout focused tests，驗證 focus order、None／destroyed、外部 focus、原生 binding 邊界、active tool 回歸與既有候選操作通過；留待 5.2 的真實按鍵／Tab／DPI 結果不得提前勾為完成。

## 5. 最終回歸與真實 Windows Tk 驗證（實作後才執行）

- [x] 5.1 執行 final regression：`.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_dxf*.py" -v`，涵蓋 Preview、Review、settings、workflow 與 module boundaries；確認無依賴跨界、無角色真相或正式資料回歸。無新失敗後不另擴大 Solver 測試；失敗不得降低 assertions，需記錄並定位。
- [x] 5.2 實際 Windows Tk smoke check，在 640×480／1100×800 與 100%／125%／150% 縮放下，檢查 header 單行、完整文字／按鈕、canvas 高度改善及定位／座標入口。分別把 focus 放在 role checkbox、batch button、說明區域附近、原始外框與 Canvas 再收合／展開，確認內部先移焦、外部不搶焦點、隱藏後連續 Tab 不進入 children；用 Space／Return 檢查 toggle／checkbox 原生 class binding 的標準啟動行為，不新增全域 binding。active tool 中 toggle 後仍 active，Escape 仍只執行既有取消。記錄各尺寸／縮放／按鍵支援、觀察與畫面證據；未支援／無法執行的項目不得宣稱通過。
- [x] 5.3 僅在實作與上述測試完成後，逐項對照 delta spec scenarios 與證據做 OpenSpec implementation verification，並執行 `openspec validate compact-dxf-preview-visibility --strict`。規劃修訂輪的 strict validation 通過不能取代本任務或 Windows Tk 驗證。
- [x] 5.4 檢查 scope 僅限顯示布局、expanded、derived summary、batch、Tk focus／keyboard 與對應 Presentation tests，保留既有未提交變更；不得改 recognition、分類、eligibility、source exclusion、selection／focus／overlay／hit 契約、Review truth、Project／paused schema、Solver、dirty、本機偏好格式／時機、geometry 或 renderer architecture。長期 truth 不變則不更新長期文件；若需要改 ownership／persistence，先回報 scope 衝突。完整回報限制與測試證據，不能將未執行的真實 Tk 項目標為通過。

實作階段 focused command：`.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_dxf_preview_visibility.py -v`；對其他指定模組使用相同 discover 形式及精確檔名。實作驗證證據見 [verification.md](../../../../tmp/compact_dxf_preview_visibility/verification.md)，其中完整區分自動測試、真實 Win32 Tk、原生按鍵支援及 fixture 限制。
