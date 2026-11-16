# 暫停圖面預覽的設計分區標註

## 閱讀導航

| 優先序 | 要回答的問題 | 文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 使用者會看到什麼變化？ | 本文件「快速摘要」「現況與目標」 |
| P0 現在必讀 | 會動到哪些功能？ | 本文件「In Scope」「Out of Scope」「不變事項」 |
| P0 現在必讀 | 怎樣才算完成？ | [delta spec](specs/design-zone-preview-annotations/spec.md) S1～S4 |
| P1 實作前閱讀 | 從哪裡停用、如何驗證？ | [design.md](design.md) D1～D4；[tasks.md](tasks.md) |
| P2 需要時再讀 | 原設計與視窗契約是什麼？ | [原啟用標註規格](../2026-11-07-add-design-zone-preview-annotations/specs/design-zone-preview-annotations/spec.md) R1～R7；[主畫面預覽規格](../../../specs/main-preview-popout/spec.md) 生命週期與視野條款 |

可先跳過原標註的 45° 分群、A／B／A 分段及文字避讓演算法細節，以及 Solver 搜尋、評分和工程鄰接規格；本案不調整這些算法。

## 快速摘要

- 現在分區標註會因角撐介入而大量重複，混合方向的分區也會產生遠離構件的大斜線，妨礙看圖。
- 已與使用者確認：DXF Review、Main 內嵌／獨立預覽及 PNG／JPEG 匯出圖片全部暫停標註。
- 「分區標註」指程式額外產生的區名、範圍線及端點短記號；同步停止為它們額外預留空間。
- 保留標註核心程式，不新增開關；設計分區設定、正式歸屬及工程用途保持原流程。
- 日後恢復顯示需另行確認需求；本案沒有自動恢復日期，也不修復既有分群／排版。

## 現況與目標

| 項目 | 現況 | 目標 |
| --- | --- | --- |
| Preview 與圖片 | 自動加上區名、範圍線及短記號 | 全部入口不產生分區標註 |
| 全圖與初始視野 | 幾何 fit 後再為標註增加留白 | 使用原幾何與內容 fit，保留一般 padding 及等比例顯示 |
| 改名／改派、縮放、重開 | 可能重建或重排標註 | 操作維持原功能，標註持續停用 |
| 分區資料與設定 | 正式資料供材料、高程及計算使用 | 完整保留，同樣可編輯、保存與重開 |

## 主要流程

```text
正式 Project／Review 資料
  → 既有構件、來源文字、尺寸與成果繪製
  → 既有內容 fit 或保留目前視野
  → 預覽／PNG／JPEG（略過分區標註及其額外 fit）
```

## 不變事項

分區清冊、指派、型式、材料、高程、計算範圍、Solver、結果驗證與保存格式不變。構件編號、尺寸、來源 TYPE／原始圖面文字、選取高亮、成果與圖例依原條件顯示；即使來源文字碰巧與區名相同，也不得按字串刪除。DXF／Excel 輸出維持原契約。

## Why

已重跑 repository 的 Y1A 範例：兩個正式分區產生 20 個顯示區塊，其中 15 支同區支撐被別區角撐切成 15 個標註。使用者選擇先暫停整套顯示，讓圖面恢復清楚，再另行討論適合的標註設計。

## What Changes

- 停用全部預覽入口及 PNG／JPEG 完整配置圖的分區標註。
- 停止標註專用 facts／分塊／文字量測／排版在正常繪圖路徑執行，移除標註專用額外 fit。
- 清除可能殘留的分區圖元與顯示快取，沿用既有 viewport、scheduler 及 surface 生命週期。
- 保留既有 projection、幾何分塊及 renderer 核心與其核心測試，更新入口整合測試以驗證停用契約。
- **BREAKING（顯示契約）**：取代現行 `design-zone-preview-annotations` R1～R7 的啟用標註要求。這是刻意修訂產品行為，沒有資料格式或工程規則變更。

## In Scope

全部入口的標註停用、專用留白停用、殘留清理、必要整合測試與視覺驗收，以及實作驗證後更新 Architecture／Workflow 的現況描述。

## Out of Scope

標註開關、設定值／環境變數／偏好保存、標註核心刪除或重構、分群與中斷算法修正、新標註樣式、分區資料遷移、分區初始化修改、工程或 Solver 政策修改，以及其他預覽效能整理。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `design-zone-preview-annotations`：以 S1～S4 的暫停顯示、原內容 fit、生命週期及資料保留契約，取代目前 R1～R7 的啟用顯示契約。移除 requirement 不代表刪除核心程式。

## Impact

- Presentation：`main.py`、`dxf_import/dialog.py` 的接入、fit 與清理流程；`MainPreviewSurface` 及 `PreviewScene` 只保留必要清理能力。
- 保留核心：Application／DXF 的 `design_zone_annotation_projection.py`、`presentation/design_zone_annotations.py`、Matplotlib／Canvas 標註 renderer。
- Tests：Main／Review 標註整合測試、視野、popout、visibility／elevation 及必要 boundary regression。
- 沿用既有架構與依賴方向；實作後調整 Architecture／Workflow 對標註啟用狀態的描述。Domain／Solver truth、API、schema 及 dependencies 不變。

## 決策狀態

使用者已確認全部入口、保留核心、不新增開關。沒有待決產品問題。若未來要恢復標註、改分群或新增切換選項，另行提出 change，不在本案實作時擴充。
