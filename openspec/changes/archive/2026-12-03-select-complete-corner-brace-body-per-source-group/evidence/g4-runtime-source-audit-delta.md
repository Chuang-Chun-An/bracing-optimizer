# G4 runtime 來源摘要補足

## 閱讀導航

- **P0 現在必讀**：本頁「變更」及「驗證範圍」。
- **P1 實作驗證前閱讀**：[逐檔 hashes／focused summary](g4-runtime-source-audit-summary.json)、[focused log](g4-runtime-source-audit-focused.txt)、[實際18B0查回](g4-runtime-source-audit-18b0.json)。
- **P2 需要時再讀**：[原窄範圍審查](g4-runtime-source-index-review.md)、[精確 production diff](g4-runtime-source-audit-production.diff)、`tmp/pre-g4-audit-delta/` 完整原始檔與 hash manifest。

## 變更

`corner_brace_body_disposition.py` 增加三個 frozen、惰性來源摘要型別。每個 root 只建立一份 `_CornerBraceRootSourceAudit`，其全部 Body dispositions 共用相同物件：

- `source_raw_indices` 保存原 GEOMETRY source 到全部 exact／tolerant raw alias indices。
- `raw_source_refs` 保存原 index、raw ID、source handle、leaf handle 及 Block instance path。
- `units` 複製原 unit key、source extent、raw extent、principal supports 及 proof kind；同時保存未歸屬 source IDs。
- 每 Body 的 `selected_source_ids` 保存原左右 RailTracks 的 GEOMETRY IDs，Body／admission／proposed signature 照原流程投影為 physical identity。

Activation 只在既有處置建立點讀取原 geometry／bundle／unit plan，一次附加共享摘要；沒有重新分組、評分、量測或改變 active membership。摘要不含 geometry、operation token、context、live unit 或 owner；不建立 SourceTable、schema、persistent alias 或跨 operation cache。

兩個新增 disposition 欄位均 `compare=False, hash=False`，所以原 semantic disposition equality、重複收集與矛盾處置的保守 blocker 判斷不受 metadata 改動。原成功 guards 不讀摘要；摘要本身不能授權停止紀錄退休。Standalone 調查 projector 可輸出摘要，Project／Review／一般 result serializers 繼續排除整份 runtime disposition。

## 驗證範圍

合併 focused **70／70 通過，0 failures、0 errors、0 skipped，8.281 秒**，其中新增 6 個來源摘要測試，涵蓋：

- 真實 Workflow 結束兩個 source operation 後，selected→raw→leaf／path→unit 仍可查，且所有 Body 共用同一 root 摘要。
- Exact duplicates／covered sources、nested reflection／scale 原 lineage；tolerant aliases 含代表 support atoms 之外的原來源。
- 既有 Y1A 雙本體案例的 4 個 cross-unit pairs，及另一實際有限幾何 fixture 的未歸屬來源。
- 故意刪掉或偽造摘要／selected IDs 時，成功與真實 connection 失敗兩個 Workflow 的 equality、hash、blocking、cache guard、diagnostics／serializer 投影保持；metadata 不授權。
- 摘要 frozen、調查輸出 detached、原完整 stop payload 保存，舊 disposition／activation／分組／ranking／active Ownership 測試繼續通過。

Actual 18B0 probe 使用目前 DXF 的 fresh Importer primitives、Workflow scope 與既有固定且未變的 admission facts，只驗證 metadata 路徑。31 Bodies／admissions 及原 geometry 均逐欄保持；兩個 operation 清除後，31 dispositions 共用一份 32 supports／140 raw refs 摘要。`GEOMETRY:00000008 → (119,120,121,122)`；raw 119 可查回 `18B0:119:0`、leaf `1896`、path `('18B0','1896')`。沒有重跑整檔 formal recognition 或 Ownership，也沒有將此 probe 當作第二份准入權限。

另執行 DXF module boundary tests **13／13 通過，39.976 秒**，結果見 [boundary log](g4-runtime-source-audit-boundary.txt)。

## Source snapshot 與限制

此補足只有兩個 production 檔及一個新增測試檔。因備份指示到達時兩個 production 檔已剛套入窄 patch，原始完整檔由精確 inverse patch 輸出至 `tmp/pre-g4-audit-delta/`，並與完整 suite 啟動前固定的 20:07:47 source hashes 逐 byte 核對一致；未回寫 production、中斷或重啟該 suite。

正式四檔 Stage F/G capture 與已啟動的完整 GUI suite 是 **pre-G4 metadata delta snapshot** 的證據；新增摘要以本頁 focused／serializer 與實際18B0 metadata probe 補驗。沒有宣稱最新 exact snapshot 已重跑完整 suite 或整檔 formal capture。效能仍為 **inconclusive**。
