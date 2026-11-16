# Maintenance 實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal](proposal.md) 的 scope／不變事項、[design](design.md) D1／D2、本文實作前閱讀。
- **P1 實作前閱讀**：D3／D4 與 A1～A8；本 change 使用 `skip_specs: true`，無產品 spec delta。
- **P2 需要時再讀**：evidence 基線／export census 與實作後 [verification](verification.md)。可先跳過 Preview、Solver 及歷史 90-code 追溯。

## 實作前閱讀

| Group | 必讀 |
| --- | --- |
| 1 基線 | proposal 的現況／不變事項；design D2／D4 |
| 2 Scanner | design D1～D3、A1～A6；原 `_producer_diagnostic_codes` 與 inventory test |
| 3 驗證 | design D3／D4、A7／A8；既有 diagnostic description-source／中文 fallback 測試 |

## 1. 基線與邊界

- [x] 1.1 保存 107／106、extra 1／missing 0／overlap 0、原失敗案例、51 處 export 語法 census 及修改前 SHA-256；核對 policy 仍為 cache marker，Planning strict validation 通過才進入 scanner 修改。（D2／D4；A8）

## 2. 最小 Scanner 分類與 Fixtures

- [x] 2.1 抽出維持原語意的最小 lexical helper，加入 export-only／同名真診斷／suffix／保守語法 fixtures；保存 red 結果，確認新 fixture 能攔截原誤判。（D1／D2；A1～A4）
- [x] 2.2 實作 module-body 單 target 靜態 list／tuple export occurrence 排除，讓分類 fixtures green；unsupported／dynamic／nested／chained contexts 保守收集，19 項既有非訊息分類不變。（D1／D2；A1～A4）
- [x] 2.3 驗證 literal／keyword、typed issue、mapping／set／tuple、動態 engineering-role codes 及 special-file context；保存 focused green，真實 `_POLICY` code 仍收集。（D3；A3／A5）
- [x] 2.4 新增未知 diagnostic occurrence 的失敗 fixture 及缺碼／額外碼／重複分類檢查；確認 catalogue contract 仍拒絕錯誤，原 inventory assertions 不變。（D3；A6／A7）

## 3. 回歸與 Implementation Verification

- [x] 3.1 重跑原 inventory、完整 test_dxf_review_items、Waler contact／initial-design cache、recognition diagnostics、catalogue／formatter／Review projection 及三組 boundary；保存真實命令、counts、logs，驗證 scanner = catalogue = 106 且 extra／missing／overlap 皆 0。（D3／D4；A5～A8）
- [x] 3.2 執行 change strict validation、最小 diff／SHA-256 scope review；確認正式測試差異限 scanner 所在檔案，production／catalogue／policy／main specs／archive 與原 assertions、非訊息清冊均未改。（D4；A8）
- [x] 3.3 完成 completeness／correctness／coherence implementation verification，逐項對照 A1～A8 與 tasks，記錄歷史 90-code follow-up；確認無新增 regression／Blocking，交使用者確認，不 sync／archive。（D1～D4；A1～A8）
