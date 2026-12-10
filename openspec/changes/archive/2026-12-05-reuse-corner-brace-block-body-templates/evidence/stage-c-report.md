# Stage C：未接線模板 helper 驗證

## 閱讀導航

- **P0／現在必讀**：下列結果與限制；本報告只證明 helper，不是正式加速結論。
- **P1／實作前閱讀**：[design D1–D5](../design.md)、[T1–T5／T7](../specs/dxf-corner-brace-block-body-template/spec.md)。
- **P2／需要時再讀**：`tmp/block_body_templates/stage-c/` 逐 root ledger 與 focused logs。

## 結果

目前 helper 以新的 actual operation owner、每 root 自己重新建立與獨立檢核的 supports，對照 Stage A 原完整流程。76 roots 中有 8 個 prototype、67 個可套用 target、1 個完整 fallback（18AE：`current_selected_window_invalid`）。67 targets 的當地 admission、完整來源 Ownership 與有限關係 gate 均成立，且逐筆通過核准 0.5／12 mm 比較。沒有以支持數相同、Body 數相同或舊 signature 代替來源映射。

18AE 的隔離 Stage A 幾何試算雖在量測預算內，加入正式既有 window 資格後不合格。本版保留原 25 mm 判斷，因此正式接線必須 fallback；不能為達到 68 hits 放寬資格。原 Stage A reference 與試算不修改。

新測試 19 項全部通過：actual definition／document／leaf 路徑、有效樣式與依賴、非單位縮放／reflection／array／extension dictionary／nested／非 LINE、外來 context、第一支關係失敗而下一支合格、180 度放置、實際正 gap、不同支持數、當地 Waler／Strut、zero／many relationship、600 mm extension、visible threshold，以及每個 0.5／12 mm 界限的下方／等號／上方 1 ULP。

## 證據與限制

- `tmp/block_body_templates/stage-c/summary.json`：76 roots、8／67／1、67 geometry budget pass／formal gate pass。
- `tmp/block_body_templates/stage-c/ledger.json.gz` 與各 root JSON：實際 Body、selected sources、unit plan、admission、完整 Ownership、舊結果與幾何差。
- `tmp/block_body_templates/stage-c-complete-focused`／`.json`：19 tests，無 skip／failure／error。
- helper 套用為不同的 `_CornerBraceTemplateGeometry` 型別，只有實際綁定的 2 tracks／1 Body，不冒充完整 core。原 raw WCS bits 不改；所有 finite fragments 仍來自當地 supports。
- 本輪為隔離 oracle，先建完整根供比較；耗時 175.88 秒不是 runtime／效能驗收。正式接線、owner 註冊、generation 失效與 fallback 仍屬 Stage D。
