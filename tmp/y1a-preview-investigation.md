# Y1A 預覽拖曳效能修正

## Analyze

Y1A v2 DXF Review 的中鍵拖曳沿既有 scheduler 重建場景。實際 Tk 量測的執行堆疊顯示，新分區標註 `layout_zone_annotations()` 在每個候選位置對全部幾何障礙逐筆求重疊，成為反覆執行的熱點。既有標註相關 27 項測試先行通過。工作目錄已有大量未提交修改，本次只修改標註排版的重疊查詢及對應回歸測試。

## Spec

- 保留 `openspec/specs/design-zone-preview-annotations/spec.md` R2～R6：分塊、候選數、候選排序、完整區名、可見性及正式資料隔離。
- 同一輸入的最終 `ZoneAnnotationLayout` 必須與原逐筆累加算法完全相同，包括重複障礙及浮點累加順序。
- 索引只存在於單次排版呼叫，不跨 snapshot、viewport 或 surface 快取。
- 不調整 DXF 辨識、工程規則、Solver、持久化或滑鼠手勢。

## Plan

1. 在 Presentation 排版核心建立單次呼叫的矩形障礙索引；以包圍盒排除確定不相交的節點，再依原順序累加真正相交障礙。
2. 原文字障礙與幾何障礙分別查詢；新放置的少量標註沿原順序追加。
3. 以原逐筆計算法為 oracle，比對多角度／縮放／密集／重複障礙的完整排版，並驗證遠處大量障礙不逐筆求重疊。
4. 執行最接近的排版與 DXF 測試，再驗證 Main 共用 renderer 及 Tk 高程／可見性；重測 Y1A 拖曳。

## Verify

- `tests.test_design_zone_annotations` 與 `tests.test_dxf_design_zone_annotations`：30 項通過，含新增 3 項原算法等價／重複障礙／查詢裁剪回歸。
- Main 標註 7 項、DXF 角色可見性 32 項、高程篩選 22 項、原生 Tk 高程與 v2 Preview 11 項均通過，共 102 項功能測試通過。
- DXF boundary 測試 12 項通過；全 repository 掃描 1 項被既有 `tmp/y1a_waler_diagnosis/probe_review.py` 的 BOM 擋住（最後修改於 2026-11-07），未修改這份無關檔案。高程篩選測試以 `PYTHONPATH=.;tests` 重跑通過。
- Tk 測試使用既有 `tmp/add_support_design_zones_and_forms/tk_runtime/{tcl8.6,tk8.6}` 設定，避免本機 Tcl 預設載入問題；沒有略過 GUI 測試。
- 同一次程序、不開 profiler，以原逐筆算法及索引算法各跑相同 12 個中鍵拖曳步驟：重繪中位數 2038.65 → 890.94 ms（減少 56.3%，約 2.29 倍）；圖元數均為 1511，12 張畫面的完整 `ZoneAnnotationLayout` 完全相等，無 Tk callback error。
- 記錄：`tmp/profile_y1a_preview_comparison.log`；重現腳本：`tmp/profile_y1a_preview.py`。這是測試環境的 UI 重繪耗時，不是使用者電腦的幀率保證；既有整圖重建成本仍存在。
- 本次產品程式只新增單次排版用的障礙矩形索引，調整共用排版內的重疊查詢。未修改 `dxf_import/dialog.py`、Solver 或任何工程模型；對比修改前快照只影響上述來源檔及測試檔。
