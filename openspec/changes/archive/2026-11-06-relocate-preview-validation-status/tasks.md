# 實作與驗證任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「In Scope／Out of Scope」，確認只調整驗證資訊的顯示位置。
- **P1 實作前閱讀**：依下表閱讀所屬任務群的 design Decision 與 spec Requirement，再進入對應程式與測試。
- **P2 需要時再讀**：[design.md](design.md)「相依與相容性」「部署與回復」；Solver、DXF Review 與保存遷移文件可先跳過。

## 實作前閱讀

| 任務群 | 必讀文件／段落 | 相關實作及測試 |
| --- | --- | --- |
| 1 移除互動預覽提示 | proposal「主要流程」「不變事項」；design D1、D4；[規格](specs/result-validation/spec.md) R1～R3 | `main.py::_draw_result_overlays`、結果 footer 刷新；`test_main_preview_popout.py`、`test_result_history_ui.py`、既有 footer layout smoke test |
| 2 圖片單行狀態 | proposal「現況與目標」；design D2～D4；規格 R1、R2、R4 | `_export_preview_image`、`_render_preview_surface`、`MainPreviewSurface.create_export`、`result_status.py`；既有匯出及 recovery 測試 |
| 3 整合驗證及文件 | proposal scope；design「Architecture Alignment」「風險與驗證」「相依與相容性」；規格全部 Scenario | 主畫面 layout、CAD interaction、驗證入口與結果 UI 測試；`docs/WORKFLOW.md` 的結果／圖片流程 |

依第 1 → 2 → 3 群實作；每群 focused tests 通過再進下一群。此檔為待實作計畫，未勾選任務不代表功能已完成。

## 1. 移除互動預覽的驗證文字

- [x] 1.1 調整 `main.py::_draw_result_overlays()`，只移除組合狀態及逐構件驗證文字，保留材料 overlay；在 `test_main_preview_popout.py` 增加 embedded／popout 的空專案、無勾選及各驗證狀態案例，同時驗證無驗證文字且工程幾何、材料排列、料長、接點、Jack 位置、ID、數量框與有效高亮保留，不按顏色刪除工程圖元。（R3；D1）
- [x] 1.2 沿用結果 footer、結果驗證／驗證明細與既有刷新；在 `test_result_history_ui.py` 驗證改勾選、工程輸入變動、驗證完成及 popout 開啟期間，結果頁的 footer／明細仍反映最新狀態與完整原因，且看圖／切換不觸發驗證或搜尋；回歸既有 layout smoke test，確認只在兩個結果頁顯示 footer，其他頁籤不增加提示。（R1～R3；D1、D4）
- [x] 1.3 執行 `.\.venv\Scripts\python.exe -m unittest tests.test_main_preview_popout tests.test_result_history_ui tests.test_main_window_layout_smoke -v`，確認 preview 切換、view／selection、最新內容與 footer 原頁籤行為通過；記錄失敗或環境 skip，不能把未執行 GUI 案例列為已驗證。（R3；D1）

## 2. 圖片使用圖框外單行狀態

- [x] 2.1 在 `_export_preview_image()` 的 export-only Figure 下緣加入「組合驗證狀態：<既有狀態標籤>」一行文字；無勾選成果直接依既有正式選用資料顯示「無勾選配置成果」。必要時在 render 前小幅調整固定邊距，沿原 renderer 保留完整配置圖。輸出測試涵蓋 PNG／JPEG、空資料及各既有狀態，驗證無原因、問題數、範圍分類或明細提示，且不執行 evaluator。（R1、R2、R4；D2～D4）
- [x] 2.2 用 Agg render 測試檢查單行文字完整、位於 Figure 邊界內且不與工程 Axes／座標標籤／標題重疊；涵蓋最長既有狀態標籤、1600×1000 最小輸出及其他既有支援倍率，驗證像素尺寸與完整內容範圍。改變原因長度及問題數時仍只顯示同一行狀態；不新增 production 文字量測、折行或截斷系統。（R4；D3）
- [x] 2.3 延伸 `test_main_preview_popout.py` 的匯出成功、取消、失敗與 recovery 測試，驗證使用目前正式狀態、不從 footer 執行訊息或舊 valid 取判定、無自動驗證／搜尋、無 dirty／結果異動，active viewport／home／倍率／selection／host mode 保持，export-only 資源完整 dispose；執行該測試與新增單行狀態測試至通過。（R1、R2、R4；D2、D4）

## 3. 整合回歸、視覺驗收與規格核對

- [x] 3.1 執行 final regression：`.\.venv\Scripts\python.exe -m unittest tests.test_main_preview_popout tests.test_result_history_ui tests.test_result_validation_entry tests.test_result_validation tests.test_result_history_actions tests.test_main_ui_layout tests.test_main_window_layout_smoke tests.test_cad_view_interaction -v`；若實際變更涉及模組邊界，再執行 `tests.test_presentation_module_boundaries`，不預設新增模組。記錄實際結果，確認驗證及預覽既有契約未變，不修改無關 Solver／DXF 功能。（R1～R4；D4）
- [x] 3.2 在可用 GUI 檢視兩種預覽的空資料／一般配置，確認驗證文字移除、工程標註保留，結果 footer 維持兩個結果頁可查；目視檢查 PNG／JPEG 的各狀態與無勾選樣本，涵蓋最小及其他支援倍率，確認圖框外單行可讀、無原因／明細提示、無遮擋／裁切且完整配置仍可讀，記錄圖片路徑及實際範圍。若分區標註已合入，再確認名稱／範圍線仍在圖內。（R3～R4；D1～D3）
- [x] 3.3 實作驗證後更新 `docs/WORKFLOW.md` 中預覽與圖片的驗證資訊位置；若新增長期 Presentation 責任，僅更新 `docs/ARCHITECTURE.md` 的受影響段落。核對文件符合實際行為、不改 Domain／Solver 文件、不提前同步主規格。（R1～R4；design「部署與回復」）
- [x] 3.4 執行 `openspec validate relocate-preview-validation-status --strict` 並完成 OpenSpec implementation verification；逐項對照規格 Scenario、tasks 與 proposal scope，確認完整原因仍由原入口／詳細輸出承擔、圖片為單行例外，驗證來源／freshness／pending 不變，沒有新增範圍推論或文字排版框架；在本 change 驗證紀錄列實際測試／目視證據、限制及未解事項。（R1～R4；design「風險與驗證」）
