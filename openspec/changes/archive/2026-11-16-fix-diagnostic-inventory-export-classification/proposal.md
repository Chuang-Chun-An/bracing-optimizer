# Diagnostic inventory 匯出名稱分類維護

## 閱讀導航

- **P0 現在必讀（3 項）**：本文「快速摘要」「現況與目標」「不變事項」。
- **P1 實作前閱讀**：[design.md](design.md) D1～D4 的 AST 邊界與驗收矩陣；[tasks.md](tasks.md)。
- **P2 需要時再讀**：實作後的 [verification.md](verification.md) 與 evidence；既有 `dxf-review-engineering-data-presentation` 的 diagnostic description-source／安全 fallback 契約。可先跳過 Preview、Solver、工程辨識與歷史 90-code 文案追溯。

## 快速摘要

- 原 inventory 測試得到 107 tokens、catalogue 106 codes，唯一 extra 是 `WALER_CONTACT_GEOMETRY_POLICY`。
- 該常數實際為 contact geometry policy／版本 tuple，用於辨識快取相容性；誤收的是 `__all__` 中的公開符號名稱。
- 只修測試 scanner 的 AST occurrence（特定語法節點位置）分類：export-symbol namespace 與 diagnostic value namespace 分開；同名真正訊息仍收集。
- 保留完整 106-code equality、三類互斥及其他收集路徑，production／catalogue 不變。使用 `skip_specs: true`，不建立產品 spec delta。

## 現況與目標

| Before | After |
| --- | --- |
| module-level `__all__` 名稱符合大寫格式就被當 code | 可靜態證明的 export-name occurrences 不進 lexical code inventory |
| scanner 107、extra 1、missing 0 | scanner = catalogue = 106、extra／missing／overlap 均 0 |
| 相同文字在不同 context 混成同一判斷 | 只排除 export occurrence，真正 diagnostic occurrence 保留 |

## 主要流程

先核對現有 export 語法及 107／106 基線 → 完成 Planning 與 strict validation → 新增失敗 fixture → 最小 scanner helper → 原 inventory、相鄰回歸及 scope hash 驗證 → implementation verification → 等使用者確認，不自動 archive。

## 不變事項

不改 diagnostic catalogue、policy 常數／值／imports／cache、recognition、Preview、工程規則、schema／persistence、main specs 或既有 archive。Importer 動態 role codes、special-file producer-context 規則、19 個既有非訊息 literals 與嚴格 assertions 保留。歷史「90-code」文字只列 follow-up，不在本次處理。不重寫整套 AST inventory framework。

## Why

匯出名稱是 Python 公開符號引用，不等於執行時發出的 diagnostic value；現有 lexical over-approximation 缺少這個分類邊界，造成 repository 回歸的 false positive。本 maintenance 修正測試觀測，不改使用者可見或工程行為。

## What Changes

### In Scope

- 在 `tests/test_dxf_review_items.py` 抽出可直接測試的最小 lexical helper，按 module-level export occurrence 分類。
- 增加 export-only、同名真正 code、`_POLICY` 真 code、既有 code 路徑、未知 code 失敗及 conservative dynamic 邊界 fixtures。
- 保存前後 inventory、產品回歸、strict validation、implementation verification 與 production／catalogue／archive 雜湊證據。

### Out of Scope

Production、catalogue、公開 API、工程／辨識政策、產品 specs、歷史數字整理、全域 suffix ignore、新 token ignore、非訊息清冊清理、producer framework 重寫與 archive。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

無產品 requirement 改變。CLI proposal instructions 明確允許 pure tooling 以 `.openspec.yaml` 的 `skip_specs: true` 省略 delta；本次僅測試 scanner 觀測修正，符合此條件。

## Impact

正式程式差異限於 scanner 所在測試檔及必要測試 fixture；新增本 change 的 planning／verification／evidence。Architecture、Domain、Solver、Workflow truth、產品診斷身分及 description-source ownership 均不變，不需更新長期產品文件。若發現需要 production／catalogue 修改或 policy 真正成為診斷，立即停止，不擴 scope。
