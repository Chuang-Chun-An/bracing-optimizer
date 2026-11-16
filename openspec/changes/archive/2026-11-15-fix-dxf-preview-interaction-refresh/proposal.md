# DXF Preview 互動刷新修正

## 閱讀導航

| 等級 | 要回答的問題 | 文件／段落 | 目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 為什麼修？ | 本文件「快速摘要」「現況與目標」 | 30 秒確認方向 |
| P0 現在必讀 | 只修哪些？ | 本文件「不變事項」「In Scope／Out of Scope」 | 確認範圍 |
| P0 現在必讀 | 怎樣算完成？ | 本文件「What Changes」 | 三項驗收目標 |
| P1 實作前閱讀 | 如何落地？ | design.md「決策 D1～D3」「白箱確認」；tasks.md §1～5 | 對齊 owner 與驗證 |
| P1 實作前閱讀 | 精確行為？ | specs/dxf-review-preview-cursor/spec.md R1、specs/dxf-review-member-selection/spec.md R2、specs/dxf-column-association-repair/spec.md R3 | 閱讀本次 delta 即可 |
| P2 需要時再讀 | 既有邊界？ | 主規格 dxf-review-member-selection 的焦點與 hidden 規則；dxf-column-association-repair 的採用／撤銷規則 | 測試相關 lifecycle 時再讀 |

本次先不用看 Solver、recognition、schema／persistence、Pan M1／M2 的算法與其他 preview 效能研究。

## 快速摘要

- hover 目前重設畫布 cursor，會破壞從外層 Frame 繼承游標的既有設計；統一使用原入口，狀態相同時不再寫入 Tk。
- 一次構件選取目前同步及重繪後各刷新明細；只抑制已確認重複的後一次，保留真實資料更新。
- 中間柱工具的提示線（overlay）重畫後可能消失；從當前選項恢復，清除時同步移除畫布與索引。
- FULL_SCENE 指整個預覽場景重建；本次保留既有觸發頻率與所有正式工程行為。

## 現況與目標

| 操作 | 現況 | 目標 |
| --- | --- | --- |
| 狀態未變的 hover | Canvas 反覆設定 cursor | 維持繼承，無多餘 native cursor 設定 |
| 選取構件 | 明細同步更新後，同輪 flush 再更新一次 | 同一結果一次必要完整刷新 |
| 柱修補中的圖面重建 | plan 尚在，提示線消失；clear 留索引 | 顯示目前草稿提示，刪除同步清理索引 |

## 主要流程

1. 使用者 hover：依既有命中語意請求游標，僅狀態改變時更新 owner。
2. 使用者選取構件：立即更新明細；同輪重繪保留圖面更新，跳過相同完整明細刷新。
3. 使用者調整柱修補選項：只更新草稿提示；合法可見重建後依當前選項恢復提示。採用、撤銷仍由原 Workflow 驗證。

## 不變事項

保持 cursor 的 hand2／crosshair／pan fleur、leave／release、tool 與視窗 lifecycle 語意；保持清單焦點、hidden／not-created Preview、selection 的 FULL_SCENE、candidate rows、正式 mutation 明細刷新。overlay 重建不提交／取消修補，不改 geometry、dirty、selection 或 identity。

## Why

前一輪 read-only audit 已提供三個可重現問題的白箱與 native Tk 證據。本次做小型互動及 correctness 修正，避免擴大成新的效能研究。

## What Changes

- R1：Preview cursor 單一 ownership；相同要求不產生多餘 native 設定。
- R2：消除同次純構件 selection 的第二次相同完整明細刷新；其他內容變更仍更新。
- R3：修補 overlay 與當前工具草稿一致，clear 同步清除 native items、scene registration 及 runtime references。

### In Scope

上述三項、對應測試、相同 Y1A 條件的前後 hover／selection 量測、strict validation 與 implementation verification。

### Out of Scope

不修改 M1、M2、prepared margin 10%、native budget 5000、adoption ratio 4、PAN_INTERVAL_MS = 8、pan coverage、guarded rebuild、release FULL_SCENE 或 viewport／hit synchronization。不取消 selection FULL_SCENE，不做 Selection／Candidate 局部 renderer、role／elevation batching、zoom／resize coalescing、cached Resume、spatial index、image cache、D8～D11 或 C extension。不改 DesignZone annotation 狀態、不重構 PreviewRenderer、不大拆 dialog.py、不修改 recognition、Solver、schema／persistence。新發現只記錄 follow-up；不自動 archive。

## Capabilities

### New Capabilities

- `dxf-review-preview-cursor`：定義 Preview 游標 owner 與 no-op 行為。

### Modified Capabilities

- `dxf-review-member-selection`：新增相同選取明細不重複完整刷新的要求。
- `dxf-column-association-repair`：新增工具 overlay clear／rebuild 的可見一致性要求。

## Impact

預計 production 修改僅 dxf_import/dialog.py，重用 PreviewScene 現有索引。新增 focused tests 與最小量測工具；不增加依賴。沿用既有 Presentation owner 與 Workflow 工程規則，不改長期 Architecture、Domain、Solver、persistence 或正式 commit／rollback truth。沒有待決產品問題；若發現無法保留上述邊界才停止重新評估。
