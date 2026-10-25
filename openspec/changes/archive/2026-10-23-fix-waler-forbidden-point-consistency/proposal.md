# 圍令禁接點數值一致性修復

## 閱讀導航

| 優先級 | 文件／段落 | 回答的問題與閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | 本文件「快速摘要」「現況與目標」 | 四處問題是什麼，改完會看到什麼？ |
| P0 現在必讀 | 本文件「不變事項」「範圍」 | 哪些工程規則保留，哪些人工結果會改變？ |
| P0 現在必讀 | 本文件「差異決策與證據界線」 | 哪些已重現，哪些只有比較漏洞證據？ |
| P1 實作前閱讀 | [design.md](design.md) D1～D4；[評估 delta](specs/waler-plan-evaluation/spec.md) 全文 | 數值、人工評估與快取如何一致？ |
| P1 實作前閱讀 | [tasks.md](tasks.md) 對應組別；[Editor delta](specs/waler-editor-result-mutation/spec.md) | 如何驗證編輯基準與交易保護？ |
| P2 需要時再讀 | [採用 delta](specs/global-waler-result-adoption/spec.md)、[保存 delta](specs/project-schema-compatibility/spec.md)；design D5／D6 | 處理來源紀錄與保存相容性時再讀。 |

本次可以先跳過 Support／Jack／必要斷點、DXF recognition、尾端調整塊的完整規格，以及封存 change 的全部歷史；需要追溯時只讀 `2026-10-18-scope-engineering-result-invalidation/design.md` D4。

## 快速摘要

- **禁接點**是圍令接頭必須避開的位置，單位為 mm；角撐距離加減後可能是浮點數。現行全域成果套用只接受整數，連 `3500.0` 都會被拒絕。
- 提案保留既有 builder／自動求解使用的實際數值，使全域採用與保存驗證接受有限的整數及浮點數。
- 人工重算目前會先四捨五入，造成距離 299.6 mm 被視為 300 mm。本提案改為依原值套用既有至少 300 mm 的限制。
- **編輯基準**是開啟 Editor 時的成果條件；**快取鍵**用來辨識可重用的求解請求。兩者須保留小數差異，不能把 5700 與 5700.4 當成同一條件。
- 不改 300 mm 工程門檻、候選數、搜尋、評分、材料政策或現有 stale／清快取保護。本輪只建立規劃文件。

## 現況與目標

| 項目 | 現況 | 目標 |
| --- | --- | --- |
| 全域成果採用 | builder 產生 `[3500.0, 4000, 4500.0]`，套用被型別檢查拒絕 | 合法數值來源可通過 staging；其他採用條件仍須成立 |
| 人工評估 | 5700.4 先變成 5700，6000 接頭被判合法 | 使用 5700.4；299.6 mm 距離判不合法 |
| 編輯基準 | 小數改變被 round 掩蓋 | 必要計算條件有實際差異時拒絕舊草稿 |
| 單支快取 | `int(point)` 使 5700／5700.4 共用鍵 | 兩個請求使用不同鍵；5700／5700.0 可視為同值 |
| 保存重開 | 共用來源驗證器拒絕合法浮點禁接點 | schema 4／來源 version 1 保留數值往返，不重算歷史成果 |

## 主要流程

1. 從正式 Project 建立圍令輸入，保留既有投影及角撐加減後的數值。
2. 自動與人工流程以相同數值送入共用 evaluator，依既有距離界線判斷。
3. 快取與編輯基準以未被截斷的條件辨識請求／成果是否相同。
4. 合法全域結果通過原子採用前檢查，來源紀錄與成果保存同一組數值。
5. 重開檔案只驗證結構，不重新求解或改判已保存 verdict。

## 不變事項

Engineering Hard Constraint 仍為 `abs(joint - forbidden_point) >= 300 mm`；不新增容差。既有整數投影規則、總長取整、材料料長、尾端調整塊／Gap、庫存、score、seed、候選保留與 Exact DP 不變。

**明確改變的人工行為**：先前因四捨五入把小於 300 mm 判成合法的人工重算，改為不合法。人工 invalid 草稿仍沿既有明確確認保存政策；no-op、取消、stale 與失敗不改正式成果。歷史檔案不在 Open／Save 時重驗或改判。

高程、JackCount、必要斷點、schema/version 等明確整數欄位不放寬。既有模態限制、資料修改失效／取消、cache 清空、原子提交及回滾政策不變。

## Why

Y1A 全部圍令最佳化回報的套用失敗已能以正式 builder 與 staging 重現，原因是來源驗證與輸入數值型別不一致。相關旁路另有精度遺失，會造成自動／人工合法性不一致，或混淆編輯基準與快取條件，應在同一個小範圍修復中封住。

## What Changes

- 明定 Waler 禁接點接受有限 `int／float`，保留實際數值，拒絕 bool、字串、null、NaN 與無限值。
- 修正全域來源驗證與保存／載入的數值契約，保持 version 1 格式與 schema 4。
- 移除人工計算、編輯基準及單支快取鍵對禁接點的有損整數轉換；更新快取版本隔離舊鍵。
- 補上由正式 builder 產生的測試、300 mm 邊界比較、來源往返與負例驗證。

## Capabilities

### New Capabilities

無；沿用既有四項 capability，避免另建平行工程規則。

### Modified Capabilities

- `waler-plan-evaluation`：明定禁接點數值保留、自動／人工距離一致及快取辨識。
- `global-waler-result-adoption`：有限禁接點來源不得因 int／float 表示差異擋住合法結果採用。
- `project-schema-compatibility`：來源 version 1 的有限禁接點數值往返與拒絕邊界。
- `waler-editor-result-mutation`：編輯基準保留必要 context 的禁接點小數差異。

## 範圍

**In Scope**：上述四處、相應型別標註、共用來源驗證的 persistence 路徑、直接相關測試；實作完成後如實更新 Solver／Workflow 的數值契約說明。

**Out of Scope**：重新設計投影或量測精度、全面整數化／Decimal 化、通用數值框架、快取完整 context 改版、跨支庫存扣用、Support 規則、DXF 辨識、重新判定歷史成果、調整關閉／取消流程與其他 change。

## 差異決策與證據界線

依既有 `waler-plan-evaluation`「既有路徑差異必須先報告並決策」，本案 B1 為：相同 `[6000, 6000]` segments、`[6000]` joints、12000 總長、blank spec 預設料長／Qty 99、20／50／30 比例、禁接點 `[3500.0, 4000, 5700.4]`；自動判 invalid，人工 validate／recalculate 判 valid。來源為 `optimize_waler.py:_build_config` 與 `plan_editing.py:recalculate/validate`。建議依原禁接點評估，理由為保留既有自動輸入與至少 300 mm 的正式門檻；改變人工原先經 round 的結果，不修改 core hard-rule／allocation／score formula。

此 B1 規則為本提案的明確設計目標，**本次 propose 不代表使用者已確認 B1 或授權實作**。後續 apply 必須先確認使用者已接受上述人工判定改變；未確認則只停在該實作 gate，不自行選擇寬鬆或折衷規則。

調查證據見 `tmp/waler_numeric_audit/reproduce.py` 與 `actual_output.json`：全域 staging 與人工評估已重現；編輯基準比較／快取鍵碰撞亦已重現，但尚未證明正常 UI 可繞過所有既有 stale、模態或清快取保護。本提案修正底層識別契約，測試不得為了展示影響而移除這些保護，也不得宣稱 Y1A 的完整 GA 已在最小案例內重跑。正式驗收測試須移入 `tests/`，不可依賴 `tmp/`。

## Impact

沿用既有 Architecture：Application 主持輸入、Editor、快取鍵與來源驗證；Algorithms evaluator 保持距離判斷；Infrastructure 沿用 Application validation，不新增工程規則；Presentation 保持採用／錯誤邊界。

預計影響 `solver_input_builder.py`、`optimize_waler.py`、`plan_editing.py`、`result_lifecycle.py`、`wales.Config` 型別標註與禁接點 issue facts 原值，以及相關測試；只在必要時調整 `project_results.py`／persistence 的診斷 context。無新依賴、schema migration 或 Domain rule 變更。Solver／Workflow 文件待完成實作驗證後才更新；propose 階段不改長期真相、主 specs 或正式程式。
