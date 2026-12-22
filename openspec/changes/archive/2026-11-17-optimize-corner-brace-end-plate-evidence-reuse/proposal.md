# 角撐端板幾何交點證據的精確重用

## 閱讀導航

| 優先 | 文件／段落 | 閱讀目的 |
|---|---|---|
| P0 現在必讀（3 項） | 本檔「快速摘要」「現況與目標」「不變事項」 | 決定是否採用最小方案 A；其餘技術細節可先跳過 |
| P1 實作前閱讀 | [design.md](design.md) D1–D5；[delta spec](specs/dxf-corner-brace-end-plate-ownership/spec.md) R1–R7；[tasks.md](tasks.md) Phase 1–3 | 精確 key、root 邊界、等價與停止條件 |
| P2 需要時再讀 | [planning evidence](evidence/README.md) E1–E5；design D6–D8 | Caller 證明、return safety、benchmark 與風險 |
| 本次可先跳過 | Solver、BIM joist、Y29 `_same_line`、cycle/BCC 演算法及 Review 顯示規格 | 均不在本 change 範圍 |

## 快速摘要

- Y05 第三層 S-BEAM 約需 120～129 秒；大量時間用於角撐端板／ownership 的重複交點判斷。`1941` 的 ownership 直接呼叫 `finite_junctions` 112,766 次，只有 824 組不同輸入。
- 選 **A：root-local、ephemeral 的 `finite_junctions` evidence reuse**。Root 是既有 exact-source group；memo 是同一次 root 評估內、相同完整輸入對應原交點結果的暫時表。
- 第一階段只有這一個 predicate；不重用 `point_in_polygon`／`polygon_line_parts` 的結果，不擴為跨 root 的方案 B 或多 predicate 的方案 C。
- 唯一預期使用者可感知的改變是等待時間可能縮短。所有角撐、輪廓、假設、歸屬、歧義、訊息、來源、順序及數值規則必須 exact 等價。
- **本輪只 Planning，待 review；沒有 apply。** 收益未驗證時停止，不透過擴張其他 cache 補足效能。

## 現況與目標

| 現況 | 目標 |
|---|---|
| 同 root 的 graph、polygon 檢核、端板錨定與包含檢查可能重複請求相同有限線段交點 | 同 root 評估中的相同合格 `finite_junctions` 請求只執行原 predicate 一次 |
| 既有 caller 各自持有 segment IDs 與證據鏈 | 只重用不可變交點 tuple，caller 照原流程附加各自 provenance |
| 既有 ownership 整體結果有 LRU | 保留原有行為；新 memo 不加入、擴充或依附該 LRU |
| 先前 20～35% 估計涵蓋多 predicate 的重複工作上界 | 本案縮為 finite_junctions-only，另測 key／lookup 成本與完整 wall time，不沿用多 predicate 收益推論 |

## 主要流程

1. 沿既有流程取得某 root 的來源與全部 body hypotheses。
2. 該 root 實際評估 ownership 時建立 private memo；graph／anchor／containment 僅轉送同一交點查詢依賴，不改演算法。
3. 完整輸入與政策可證明相同時使用已計算的不可變交點；miss 或無法證明時執行原 predicate。
4. Caller 依原順序建立自己的證據、假設、歧義與診斷。
5. 正常返回或例外離開皆清空 memo；下一 root、Review／DXF／Resume 不帶入這份表。

## 不變事項

不改 candidates、contours、rail/body hypotheses、end-plate ownership、ambiguity／unresolved、messages／diagnostics、geometry tolerance、provenance、ordering、Recognition／Review 工程規則及人工決策。原 `finite_junctions` 的算式與回傳排序不改；不新增工程限制、schema、持久化或外部相依。

## Why

已保存的 read-only 調查顯示，本案主要成本不是 cycle enumeration 或缺少 BCC，而是大量 contour × body × terminal 組合下反覆執行精確幾何判斷。先只重用 `finite_junctions`，可用最小風險檢驗是否取得實際收益。

## What Changes

### In Scope

- 白箱證明所有 `finite_junctions` caller、實際輸入、數值相依與 return contract。
- 僅規劃 root-local finite-junction memo 與傳遞依賴的最少介面調整；保留未提供依賴時的原始呼叫。
- 同 root 的四類原呼叫路徑都可使用同一 memo；這不代表重用其他 predicate 的結果。
- 建立 bit-exact key、保守 fallback、return safety、生命週期與無效相依的停止契約。
- 使用既存 canonical reference，先最慢 roots、再完整 S-BEAM、最後整份辨識的等價及效能驗收。

### Out of Scope

Cycle enumeration、BCC、contour 刪減、candidate cap／timeout、shortest／smallest polygon、geometry tolerance、ownership 判定規則、RailTrack 重寫、其他 predicates 的 cache、Y29 `_same_line`、高程／來源查找、Review confirmation、BIM joist、Solver、schema／persistence、C/native extension，以及任何新 global／module persistent／LRU／cross-root／cross-DXF／Resume cache。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-corner-brace-end-plate-ownership`：增加 exact-input evidence reuse 的透明性、operation lifecycle、fallback 與可檢核效能驗收契約；既有四項工程／辨識 requirements 原文與行為不變。本次新增要求屬 Implementation Detail，不是 Engineering Hard Constraint。

## Impact

- 預期 production scope：`dxf_import/corner_brace_end_plate_geometry.py` 的 private memo／可選查詢依賴與原路徑 fallback；`dxf_import/corner_brace_end_plate_ownership.py` 的 root ownership lifecycle 與參數轉送。精確方案見 design D2–D5。
- 未來驗收 scope：對應 focused tests 與一支獨立 benchmark 工具；本輪都不實作。`recognition.py`、`importer.py`、Review、Domain、Solver 與來源 DXF 不預期修改。
- 沿用現有 DXF subsystem 架構；不改 Architecture／Domain／Solver／Workflow 的既有工程 truth。本輪不修改主規格或長期文件。
- 原始 correctness reference 位於 `tmp/corner_brace_contour_investigation/`，不重建或放寬 golden；planning evidence 固定來源 hash 與讀取方式。
- Blocking：目前沒有未決產品選項。Key／依賴／return 不能證明安全，或實測 lookup 成本抵銷收益時，停止並回報；不自動擴成 B／C。
