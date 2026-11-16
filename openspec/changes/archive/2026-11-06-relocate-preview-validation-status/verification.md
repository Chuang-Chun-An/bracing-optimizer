# relocate-preview-validation-status 實作驗證紀錄

## 閱讀導航

| 分級 | 文件／段落 | 用途 |
| --- | --- | --- |
| P0 現在必讀 | 本頁「驗證結論」「已知限制」 | 確認完成範圍與實際驗收邊界 |
| P1 實作前閱讀 | 本頁「規格與實作對照」「設計一致性」；[spec.md](specs/result-validation/spec.md) R1～R4 | 追查每項行為的程式及測試證據 |
| P2 需要時再讀 | 本頁「測試紀錄」「目視驗收」；[tasks.md](tasks.md) | 重跑測試或檢查樣本 |

可先跳過其他 active changes、Solver 搜尋與 DXF 辨識文件；本案不修改其工程規則。

## 驗證結論

驗證日期：2026-11-06。Schema：spec-driven。

| 維度 | 結論 |
| --- | --- |
| Completeness | 10 項任務完成，4 項 requirement、12 個 scenario 已對照 |
| Correctness | 最後整合回歸 96 tests 全部通過、0 skipped；補強非空選取高亮的匯出保持測試另通過 |
| Coherence | D1～D4 符合；無新的驗證來源、scope 推論或文字排版系統 |

沒有本 change 尚待處理的 CRITICAL／WARNING。程式與相關文件已完成；2026-11-06 已同步主規格並封存。封存時主規格驗證為 65 passed、0 failed，本案嚴格驗證通過；未重跑程式測試，沿用下列實作驗證紀錄。封存結果另已寫入開發歷程。

## 實作範圍

- `main.py::_draw_result_overlays()` 僅移除原組合狀態、原因及逐構件驗證文字，保留後續 Waler／Support 材料繪圖。
- `_export_preview_image()` 在共用 renderer 完成後呼叫 `_draw_export_validation_status()`；以 Figure 座標 `(0.125, 0.02)`、10 pt 加入單行文字。
- 有選用成果時只讀 `current_validation['combination']` 與既有 `status_text()`；無選用時顯示「無勾選配置成果」。不讀 footer 執行訊息或 saved valid 作判定，不執行 evaluator。
- 使用原下緣空間，不變更 Axes、Figure 尺寸、DPI 或倍率。材料圖、料長、接點、Jack 位置、構件 ID、數量框及有效高亮保持。
- 結果 footer、明細、歷史、驗證流程及 Excel／DXF exporter 沒有本 change 的 production 修改。只更新 `docs/WORKFLOW.md` 的預覽／圖片資訊位置；無新的架構責任，故未修改 Architecture／Domain／Solver 文件。
- 工作區同時存在其他變更，包括 Main 的 SharedLayoutGroup 欄位；本案保留它們，沒有將其納入本 change 或還原。未執行 Git state-changing 操作。

## 規格與實作對照

| Requirement／Scenario | 實作與驗證證據 |
| --- | --- |
| R1 修改後舊綠燈 | `test_result_history_ui.test_popout_keeps_validation_in_results_and_details_after_selection_and_engineering_edit` 走正式工程提交，檢查 pending／原因、驗證後不合法及實際明細視窗；preview 無驗證文字 |
| R1 圖片省略原因但正式資訊完整保留 | PNG／JPEG 測試注入長原因與 20 項問題，輸出只留狀態，前後正式 payload 相同；既有 delivery 測試保持 Excel／DXF 原狀態明細契約 |
| R2 未完成結果匯出 | 圖片 incomplete 狀態直接投影，無選用材料不補案；`test_result_history_delivery.test_excel_and_dxf_pending_and_missing_status_without_evaluation` 檢查 W2 缺少方案的輸出與不重驗 |
| R2 待驗證時直接看圖及匯出 | 全狀態 preview、PNG／JPEG 測試包含 pending；以 evaluator mock 拒絕任何暗中驗證 |
| R3 空專案看圖 | empty／geometry-only／unselected 兩種 preview 測試，保留數量框與安全空視野，沒有待驗證文字；實際 Tk 空專案目視確認 |
| R3 雙螢幕查看待驗證配置 | 實際 Tk popout 開啟期間走改勾選與工程修改，結果頁 footer 更新且沒有自動驗證；圖面及明細仍可用 |
| R3 切換到其他頁籤 | 新增 popout 整合測試及既有 footer layout smoke test，檢查兩結果頁可見、其他頁隱藏，不在 popout 新增提示 |
| R3 驗證完成後保留圖面內容 | pending／passed／failed／incomplete／not_evaluable 全部檢查工程／材料標示、高亮與 popout，正式 payload、dirty 不變 |
| R4 待驗證成果匯出圖片 | 實際 PNG／JPEG 檔案的格式、1600×1000 尺寸及圖框外單行文字檢查；與 footer 的假「通過」字串無關 |
| R4 不同狀態與大量問題 | 五種組合狀態 × PNG／JPEG；超長原因與大量 issues 不進入圖片，保留原正式資料 |
| R4 沒有勾選成果時匯出 | empty／geometry-only／全部取消選用都只顯示「無勾選配置成果」，不創建歷史、不改 payload、不驗證 |
| R4 倍率與視野保持 | 100／200／400／800% 都 render 後檢查像素尺寸、完整工程範圍與文字 bounding box；成功／取消／失敗／recovery 回歸保持原視野、home、倍率、選取、payload 及 host，釋放 export-only 資源 |

測試位置：`tests/test_main_preview_popout.py`、`tests/test_result_history_ui.py`、既有 `test_main_window_layout_smoke.py`、`test_result_history_delivery.py` 及驗證／CAD 回歸。

## 測試紀錄

| 命令／範圍 | 結果與紀錄 |
| --- | --- |
| `python -m unittest tests.test_main_preview_popout tests.test_result_history_ui tests.test_main_window_layout_smoke -v` | 49 passed，0 skipped；`tmp/preview-validation-group1-gui.log` |
| `python -m unittest tests.test_main_preview_popout -v` | 35 passed；含圖片新增案例；`tmp/preview-validation-group2.log` |
| `python -m unittest tests.test_main_preview_popout tests.test_result_history_ui tests.test_result_validation_entry tests.test_result_validation tests.test_result_history_actions tests.test_result_history_delivery tests.test_main_ui_layout tests.test_main_window_layout_smoke tests.test_cad_view_interaction -v` | 96 passed，0 skipped；`tmp/preview-validation-regression.log` |
| `python -m unittest tests.test_main_preview_popout.MainPreviewRenderingTests.test_export_is_disposable_and_side_effect_free -v` | 補強非空選取、高亮與倍率前後一致後通過；`tmp/preview-validation-selection-check.log` |
| `openspec validate relocate-preview-validation-status --strict` | 通過 |
| `git diff --check`（本案涉及的 Main、兩份測試及 Workflow） | 通過；沒有 whitespace error |

以上 Python 使用專案 `.venv/Scripts/python.exe`。最初沙箱測試因 Tcl 無法初始化而跳過 18 項，該輪不作 GUI 驗收證據；改在可初始化 Tcl/Tk 的一般權限環境重跑後全部執行通過。未刪測試或降低 assertions，未新增模組邊界，故沒有額外的 boundary／Solver regression 要求。

## 目視驗收

- 使用短生命週期合成 QA 視窗，實際查看 configured／empty 的 Main embedded，並透過原工具列開啟 popout。兩種視窗均無驗證文字／替代狀態列。
- configured 顯示 W1、S1、B1、材料料長、接點、Jack 位置、數量框及 W1 高亮；footer 顯示 pending 與原原因。empty 只保留安全空圖及零數量框，pending 提醒留在結果區。
- GUI 截圖已在本次對話中檢視，未重新保存 Computer Use 的 screenshot payload。臨時 helper 為 `tmp/preview_validation_gui.py`，不保存 Project，驗收後已關閉 QA 視窗。
- 以原圖片匯出入口產生 13 個樣本：五種狀態及無選用，各 PNG／JPEG 100%；另含最長標籤的 200% PNG。`tmp/preview-validation-qa/manifest.json` 記錄檔案、實際文字、尺寸及文字區域。
- 已檢視 100% 完整配置 PNG、JPEG、無選用圖片，以及 `status-contact-sheet.png` 的全部樣本文字：單行完整、不遮圖、不出現原因或明細提示。200% 樣本原始像素驗收與全部倍率的版面測試通過。

## 設計一致性

- D1：移除的是驗證文字區塊，不是依函式或字色刪圖；棕色 Jack 標註仍在。
- D2：單行狀態只由匯出入口呼叫，不依 active／owner／staging 猜測顯示用途。
- D3：固定單行 Figure 文字，沒有原因量測、折行、截斷或新排版框架；沒有縮小工程 Axes。
- D4：沿原 `current_validation` 與正式選用，沒有改 evaluator、freshness、pending policy、cache、schema 或 persistence。

## 已知限制

- GUI 目視使用合成空專案與一般配置，未實際跨兩台實體螢幕移動；surface 切換、視野及縮放由既有回歸與實際 popout 驗收涵蓋。
- `add-design-zone-preview-annotations` 的分區標註尚未接入目前 Main renderer，本輪不聲稱已驗證未來標註的視覺共存；本案保留工程繪圖路徑，也不增加 validation 避讓邏輯。
- 未新增 640×480 圖片選項、整份原因報告或常駐 footer；使用者仍需回結果頁查完整判定。這些是已核准範圍，不是未完成任務。
- 工作區既有其他變更仍需各自驗證；本紀錄只宣告本 change 的完成度。
