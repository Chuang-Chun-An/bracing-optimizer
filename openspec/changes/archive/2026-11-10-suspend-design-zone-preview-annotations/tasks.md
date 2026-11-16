# 暫停分區標註的實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要／In Scope／Out of Scope」、[delta spec](specs/design-zone-preview-annotations/spec.md) S1～S4、本文件「實作前閱讀」。
- **P1 實作前閱讀**：依下表閱讀對應 [design.md](design.md) 決策，完成當組最近測試後再進下一組。
- **P2 需要時再讀／可先跳過**：原 45°／中斷／排版算法與 Solver 規格可先跳過；不修改核心與工程規則。

## 實作前閱讀

| 任務組 | Proposal 範圍 | Design | Delta spec | 對應現有程式／測試 |
| --- | --- | --- | --- | --- |
| 1 Main | 現況與目標、不變事項 | D1～D3 | S1～S4 | `main.py::_render_preview_surface()`、`MainPreviewSurface`、`test_main_design_zone_annotations.py` |
| 2 Review | 主要流程、In／Out of Scope | D1～D3 | S1～S4 | DXF scene／局部刷新、`test_dxf_design_zone_annotations.py` |
| 3 整合 | 不變事項、Impact | D4、Architecture Alignment | S1～S4 | popout、visibility／elevation、分區往返及 boundary tests |
| 4 驗證與文件 | Why、決策狀態 | D4、風險與相容性 | S1～S4 與移除 R1～R7 的遷移說明 | Architecture／Workflow 現況段落、Y1A 實案 |

以下勾選反映實作進度；驗證證據與未完成事項見 [verification.md](verification.md)。

## 1. Main 共用繪圖入口停用

- [x] 1.1 在 `main.py::_render_preview_surface()` 停止標註 projection／installer 接入，保留原構件、成果、編號及選取繪製；更新 Main 整合測試，以實際無 zone artist／圖元及核心 mock 未被呼叫驗證 embedded 與 export-only 路徑。（S1、S4；D1）
- [x] 1.2 去除 Main 標註專用加點與額外 fit，保留實際繪圖邊界、一般 padding、aspect／home 與 preserve-view；以同內容長短區名、正常內容預期 bounds、反覆全圖及 preserve-view 測試驗證。（S2；D2）
- [x] 1.3 在原重建／dispose 路徑清除殘留 zone artist 與引用，保留 `MainPreviewSurface` 清理欄位；植入殘留 artist，驗證清理可重複執行、其他 artists／selection targets 不受影響，執行 `tests.test_main_design_zone_annotations`。（S3、S4；D3）

## 2. DXF Review 全圖與局部刷新停用

- [x] 2.1 將 DXF `_rebuild_zone_annotation_layer()` 改為僅清專用圖層／顯示快取並返回，正常路徑不再取分塊或呼叫 adapter；更新 Review 整合測試，覆蓋完整與局部刷新、角色／高程篩選及 viewport 事件，驗證零標註且保留工程圖元／命中。（S1、S3、S4；D1、D3）
- [x] 2.2 去除 `_rebuild_preview_scene()` 標註專用 fit 與僅供它使用的判斷，保留幾何 padding、focus、全圖及空畫面 fallback；以正常內容 bounds、長短區名及 preserve-view 比較驗證無額外留白，執行 `tests.test_dxf_design_zone_annotations`。（S2；D2）
- [x] 2.3 補 Review 殘留 layer／facts／blocks／layouts 清理及同名來源文字案例；驗證只移除專用顯示內容，不改 source text、工程 layer、有效選取或正式 Review state，最近的 Review 測試通過。（S1、S3、S4；D3）

## 3. 跨入口與正式資料保護

- [x] 3.1 在 Main 整合測試覆蓋 embedded → popout → embedded、正式刷新、Project 切換及 recovery export-only 入口；實際寫出 PNG／JPEG 並驗證繪製來源無標註、資源釋放且 active viewport／shared selection／dirty／正式資料快照不變。（S1、S3、S4；D4）
- [x] 3.2 在 Review 整合／現有 GUI 測試覆蓋重開、Pause／Resume、分區改名／改派與來源更新後仍停用；沿既有分區保存往返測試確認設定仍可提交／保存／恢復，不新增 migration／顯示偏好，legacy／v1 維持原模式。（S1、S3、S4；D4）
- [x] 3.3 保留 `tests.test_design_zone_annotations` 的核心 projection／分塊／排版測試及核心模組 callable contract；依新規格更新產品整合 assertions，禁止用刪測試、skip 或減弱無關保護過關，執行三個標註測試模組確認產品停用與獨立核心可同時成立。（S1～S4；D3、D4）

## 4. 最終驗收、文件與 OpenSpec 驗證

- [x] 4.1 執行最終 regression：三個標註模組、`tests.test_main_preview_popout`、`tests.test_dxf_preview_visibility`、`tests.test_dxf_preview_elevation_filter`、`tests.test_member_design_preview_gui` 及最近的分區保存／Review 續作測試；另執行 `tests.test_application_domain_boundaries`、`tests.test_dxf_module_boundaries`、`tests.test_presentation_module_boundaries`。記錄命令、結果與任何失敗；只有新變動或未解疑慮才擴測。（S1～S4；D4）
- [x] 4.2 實際目視 Y1A Review、Main 內嵌／獨立預覽及 PNG／JPEG，確認重複區名、大斜線與專用留白消失，原幾何／編號／來源文字／成果保留；記錄畫面尺寸、DPI、截圖及限制，補看同名來源文字案例，不以 assertion 代替目視。（S1、S2、S4；D4）
- [x] 4.3 在實作及驗證完成後更新 `docs/ARCHITECTURE.md` 分區 ownership／標註段落與 `docs/WORKFLOW.md`「v2 分區預覽標註」，說明入口停用、核心保留、無開關及資料契約不變；核對文字不再宣稱正常入口自動標註，且不更動 Domain／Solver 文件。（S1～S4；D3、相容性與導入）
- [x] 4.4 執行 OpenSpec implementation verification，逐項對照 S1～S4、design D1～D4、proposal scope 與上述驗收證據；執行 `openspec validate suspend-design-zone-preview-annotations --strict`，確認未增加開關、schema、工程／Solver 修改或不相關重構，列出未解事項。主規格同步／archive 留待另外指示，本任務不自動執行。（S1～S4；全部決策）
