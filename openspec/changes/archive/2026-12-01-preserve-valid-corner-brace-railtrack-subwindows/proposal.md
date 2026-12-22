# Proposal

## 閱讀導航

- **P0 現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」及「In Scope／Out of Scope」。
- **P0 現在必讀**：[dxf-corner-brace-canonical-finite-support-core delta](specs/dxf-corner-brace-canonical-finite-support-core/spec.md) 的「RailTrack 視窗必須先驗證再判定 maximality」。
- **P1 實作前閱讀**：[design.md](design.md) 的 D1–D5，以及 [canonical finite support core 主規格](../../specs/dxf-corner-brace-canonical-finite-support-core/spec.md) R3「方向 seed 須基於 continuous support 且完整列舉」。
- **P1 實作前閱讀**：`dxf_import/corner_brace_recognition.py` 的 `build_corner_brace_rail_tracks()` 與 `tests/test_corner_brace_recognition_evidence.py` 的方向、25 mm spread 及順序不變性測試。
- **P2 需要時再讀**：Body selection、principal outer support、visible-length、Terminal／Ownership、relationship、repair、persistence及 Solver specs 可先跳過；本 change 不修改這些政策。

## 快速摘要

- 現行 RailTrack builder 先依每條線第一端點建立 `25.0 mm` 視窗並刪除其子視窗，之後才以所有有限端點驗證；若大視窗失敗，先前合法的 singleton 或較小子視窗已無法恢復。
- B1 改為只在通過完整有限端點、方向與既有 `25.0 mm` 邊界的視窗之間判定 maximality，確保合法子視窗不會被無效超集合遮蔽。
- `25.0 mm` 仍是嚴格既有邊界：等於 25 mm 可成立，`nextafter(25, +∞)` 不成立；不新增 epsilon、rounding、座標量化或 Y05／H350 特例。
- Y05 第三層 8 個已確認 H1 roots 應恢復缺失的 outer-source RailTrack及可供後續評估的約 350 mm Body evidence；是否成為 formal CornerBrace 仍由既有後段規則決定。
- 不處理 B2 的主外側支持判定、寬度／中心線量測或 Body winner；也不承諾把 16 支 H350 全部自動正式化。

## 現況與目標

「RailTrack 視窗」是同一方向 hypothesis 下，normal spread 不超過 `25.0 mm` 的有限支持集合；「maximal」表示在所有合法視窗中，沒有另一個合法視窗完整包含它。

| | Before | After |
| --- | --- | --- |
| 視窗初選 | 只看各線第一端點的 normal offset 建立候選集合 | 候選集合必須以該方向 frame 中全部有限端點通過既有方向及 `25.0 mm` spread 才算合法 |
| maximality | 在完整有限驗證前先刪除被包含的子視窗 | 只在合法視窗之間刪除真正非 maximal 的視窗 |
| 無效超集合 | 超集合稍後失敗時，合法 singleton／子視窗已遺失 | 無效超集合沒有遮蔽效力；合法子視窗仍可形成 RailTrack |
| 數值邊界 | 已有 25 mm exact pass／下一個 binary64 值 fail | 保持相同，不以 epsilon 把超界視窗變合法 |
| 後段結果 | 缺少 Track 使部分合法 outer pair 根本無法建立 | 恢復 Track／pair／Body 的完整輸入；後段仍按原 admission、ownership、selection及 formalization 判定 |

## 主要流程

```text
同 root、同 scope 的 finite physical supports
  → 依既有 >=100 mm seed 建立方向 hypothesis
  → 列舉可能的 normal-offset windows
  → 以同一代表方向檢查每條線的全部有限端點
  → 保留完整 spread <=25.0 mm 的 valid windows
  → 只在 valid windows 中取 maximal sets
  → 依既有 deterministic identity 建立 RailTracks
  → 原樣進入 track pairs、Bodies及後段流程
```

無效大視窗可被拒絕，但不得同時刪除其中仍符合所有既有條件的子視窗。新增 RailTrack 只表示候選列舉恢復完整，不代表它已通過 Body、relationship、Terminal、Ownership或正式化。

## 不變事項

- `>=100.0 mm` direction seed、方向差 `<=2°`、normal spread `<=25.0 mm`、track seam、pair及 Body hard gates不變。
- `25.0 mm` 不增加容差；正確等號、1 ULP 小於／大於邊界及 binary64 行為不變。
- 不改 tolerant physical-support equivalence、raw fragments、source handles、Block lineage、binary64 endpoints或 provenance。
- 不改 Body width／midline量測、principal outer-support角色、count-first selection、visible-length、Terminal、Contour、Ownership、relationship及 diagnostics winner政策。
- 不修改 DXF、golden、saved corpus、Project／Review schema，不建立 cache、feature flag或 Y05 root／handle規則。

## Why

目前 RailTrack 的 maximality 判定早於完整有限端點驗證。只要第一端點看似落在 25 mm 內、但斜線另一端使完整 spread 超界，或完整 binary64 投影比 25 mm 大極小量，無效大視窗就會先刪掉仍合法的子視窗，造成真實 physical support 完全沒有 RailTrack。

Y05 第三層已有 8 個 H350 roots 受到這個通用順序錯誤影響。B1 需要先恢復合法候選的完整列舉，讓後續 B2 與既有 admission／ownership 能在正確輸入上判斷，而不把 H350、名義寬度或特定 handles 寫入產品規則。

## What Changes

### In Scope

- RailTrack window 先以同一 direction frame 的全部有限端點驗證方向與 `25.0 mm` normal spread，再在 valid windows 中判定 set maximality。
- 無效超集合不得 suppress 其中合法的 singleton 或子視窗；合法非等價視窗仍須完整保留。
- Track identity、內容及 ordering 仍由既有 deterministic geometry／source facts建立，輸入順序與線段正反向不得影響結果。
- 補齊 exact 25 mm、1 ULP 小於／大於、短平行線、合法 singleton／子視窗、`<=2°` 斜線、反向線、permutation及 nested Block transform後世界座標的 focused tests。
- 以目前正式 Y05 第三層資料逐筆驗證 8 個 H1 roots：缺失 outer source 必須出現在合法 Track，並形成可供既有後段判斷的約 350 mm Body evidence。
- 比較全部 16 個 H350 roots及 Y05 全檔新增的 Tracks、pairs、raw／structured Bodies、diagnostics與正式結果；每筆新增須能回到合法有限視窗，不得將超界工程線合進同一 Track。
- 回歸既有 H300 formal CornerBraces、compound／多 Body cases、manual／elevation／protected／pending／excluded及 Y29 CornerBrace fixtures。

### Out of Scope

- 定義或選擇 outer principal supports、依最長外側線挑 Body、修改 `select_corner_brace_body_outcome()`，或處理 7 個 H3 selection roots。
- 修改 Body width／midline量測、nominal H300／H350寬度、visible-length、600 mm外延、Terminal、Contour、Ownership或relationship政策。
- 新增任何 `25.0 mm` epsilon、近似共線、rounding／quantization、pixel tolerance、first-point特例或 nested-transform特例。
- 保證新增 Body 被選為 final winner，或預填 Y05 76 支 formal CornerBrace；formal結果必須由既有後段證據決定。
- 修改人工 target、repair、source exclusion、Resume、persistence、DXF、golden、saved corpus或 Solver。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-corner-brace-canonical-finite-support-core`：R3 的完整 RailTrack window 列舉需先以全部有限端點確認合法性，再只在合法集合中判定 maximality；無效超集合不得刪除合法子視窗。

## Impact

- **受影響程式**：`dxf_import/corner_brace_recognition.py` 的 `build_corner_brace_rail_tracks()` 及直接對應的 CornerBrace evidence／canonical core tests。
- **受影響輸出**：修正會增加先前因順序錯誤遺失的合法 RailTracks，並可能連帶增加 pairs、raw Bodies及 structured evidence；這些是本 change 預期且必須逐筆驗證的 automatic 差異。
- **Architecture**：維持 DXF recognition pure operation 的既有責任及依賴方向，不新增跨層服務或持久狀態。
- **Domain／Workflow／Solver**：只修正 CornerBrace recognition 的候選完整性；不新增工程尺寸政策，不修改 Review transaction、persistence、Solver或材料 truth。若驗證完成，長期 Architecture 只需在既有 CornerBrace canonical core 描述中補充 valid-window maximality順序；Domain／Solver／Workflow文件預期不需改動。
- **相容性**：沒有 schema migration、public API或人工資料格式變更。Automatic diagnostics／candidate counts可因恢復合法候選而改變，但 source provenance、diagnostic owner及 completion blocker政策不變。

## 尚未決定事項與重新評估條件

沒有尚未決定的產品政策。若 Apply 發現要保留合法子視窗必須放寬 `25.0 mm`、方向 `2°`、合併正 gap、修改 Body selection，或無法以完整有限端點形成 deterministic valid-window集合，應停止並回報具體反例；不得把該問題併入 B1 或以 Y05特例繞過。
