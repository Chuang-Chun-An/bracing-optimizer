# 圍令正式化後更新支撐連接錯誤

## 閱讀導航

| 優先序 | 要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 1 | 這次修什麼？ | 本文「快速摘要」「現況與目標」 | 了解已重現的錯誤與修補效果 |
| P0 現在必讀 2 | 操作與範圍會變嗎？ | 本文「主要流程」「不變事項」「In Scope／Out of Scope」 | 確認維持既有正式化操作及工程規則 |
| P0 現在必讀 3 | 何時能換掉舊錯誤？ | 本文「三個範圍與三種結果」；[規格](specs/dxf-waler-engineering-line-repair/spec.md)「Affected 但未完成重驗不得清舊診斷」等 scenarios | 區分需要重驗、完整重驗及可取代的診斷 |
| P1 實作前閱讀 | 如何接入現有流程？ | [設計](design.md) D1～D4、Architecture Alignment；[任務](tasks.md) | 理解診斷重建、來源歸屬及交易邊界 |
| P2 需要時再讀 | 續作或其他工程規則如何處理？ | [主規格](../../specs/dxf-waler-engineering-line-repair/spec.md)「只解除被人工裁決取代的問題」「人工裁決必須可安全保存與重驗」；`docs/WORKFLOW.md`「Provisional Waler 人工正式化」 | 查既有人工裁決與恢復契約 |

本次先不用看 Solver 搜尋／評分、材料配對、圍令散線辨識與輸出規格。**診斷**指問題清單中的錯誤或警告；**正式接觸面**指支撐頂到的圍令線；**重建**指依目前人工線重新判定連接與問題，而非只刷新畫面。**AffectedMemberSet** 是需要重驗的構件；**ReevaluatedMemberSet** 是已完整判定目前結果的構件，包含目前仍非法者；**ReplaceableDiagnosticSet** 才是有充分歸屬及重驗證據、允許取代的舊診斷。精確契約見規格新增規則與 design D1／D2。

## 快速摘要

- 已以實際 DXF 辨識流程重現：圍令正式化後，支撐兩端已正確連接，舊的「圍令接觸位置無法確認，相關構件未建立正式連接」仍阻擋匯入。
- 修補目標：完成正式化時，受影響支撐與斜撐的連接狀態、錯誤訊息及完成匯入資格必須一致。
- 需要重驗不等於有權清除錯誤。完整判定合法時清除可取代的舊失敗；完整判定仍非法時，以目前理由取代舊理由並維持阻擋；工程重驗不完整則整筆回到提交前狀態。
- 工程重驗已完整、但舊訊息歸屬不明時，保留該訊息原欄位及阻擋語意，不猜測刪除，也不把它混同工程重建失敗。
- 沿用既有點位／CAD 正式化及安全續作流程，不改幾何門檻、來源辨識、人工權限或 Solver。

## 現況與目標

| 現況 | 目標 |
| --- | --- |
| 中間圍令因兩側都有支撐而為暫定狀態，兩支支撐產生正式連接失敗 | 正式化前維持原診斷，不預先隱藏問題 |
| 正式化後支撐已連接兩端圍令，舊正式連接失敗仍留在問題清單 | 完整工程評估成立後，以目前結果取代有唯一歸屬及相同 producer／family 的舊診斷 |
| 舊錯誤使 `can_import` 持續為 false | 沒有其他阻擋問題時可完成匯入；有其他問題仍阻擋 |
| 同一人工決策可能在續作時重播 | 正式採用、再次採用、暫停續作及同來源還原使用相同修補語意 |

## 主要流程

1. 使用者選擇暫定圍令，從既有「圍令正式化」採用點位清單或 CAD 線。
2. 系統先在尚未提交的結果中採用人工線，建立 AffectedMemberSet，只決定哪些支撐／斜撐需要重新評估。
3. 每個需要重驗的構件均完成目前工程評估，才進入 ReevaluatedMemberSet；完整結果可以合法，也可以仍非法。任何必要評估不完整皆屬 integrity failure，整筆不得提交。
4. 僅對已完整重驗、舊診斷可唯一歸屬且 producer／family 與本次評估相符、舊工程理由已被完整取代者，建立 ReplaceableDiagnosticSet，投影目前診斷。其他舊訊息原樣保留。
5. 一次提交人工正式線、構件連接、同一 staged result 的問題清單與完成資格。完整判定仍非法時可一起提交人工線與目前 blocker；不可提交其他構件新狀態配重驗不完整構件的舊狀態。

## 不變事項

- 人工線仍是圍令接觸面，只有明確按下「採用正式圍令」才建立人工正式權限。
- 不因圍令已正式化就認定所有支撐成功；有限交點、長度、高程、唯一連接與兩端圍令等既有工程限制持續適用。
- 不按錯誤文字或錯誤代碼全案刪訊息；未知、無法唯一歸屬及其他來源問題不能被猜測清除。
- Diagnostic code 只是分類，不能作 ownership identity；不得以顯示 ID、最近幾何、任一 handle 交集或 list position 授權取代。
- 支撐側不明仍允許人工正式線成立；後續背填／寬度調整沿用原阻擋規則。
- 不改原始 DXF、已完成 Project、Review／Project 保存格式、材料或 Solver。

## 三個範圍與三種結果

| 範圍／結果 | 最終意思與處理 |
| --- | --- |
| AffectedMemberSet | 既有 repair evidence 表示本次可能改變連接 truth 的 Strut／Brace；僅決定重算名單，不具有診斷刪除權限 |
| ReevaluatedMemberSet | 本次已完成全部適用 current engineering assessment 並有連接及診斷 outcome 的構件；「完整」不代表「合法」 |
| ReplaceableDiagnosticSet | 屬於已完整重驗構件、以角色＋完整正規化來源身分及 producer／family 唯一歸屬，且舊工程理由已被本次評估取代的本案兩類舊診斷 |
| Current valid | 可取代的舊失敗消失，不產生該已解決連接問題的替代 blocker |
| Current complete-invalid／blocked | 可取代的舊理由由目前理由取代，構件仍受 blocker 限制，`can_import=false`；合法人工正式線可一起提交 |
| Reevaluation incomplete | 例外、必要事實缺漏、部分或矛盾結果、無法建立必要 outcome 均屬 integrity failure；整筆 staged mutation 拒絕，保留全部 committed state |

舊 diagnostic provenance 不唯一只表示不能安全取代該筆訊息：工程評估完整時仍保留該訊息及其既有 severity／完成資格語意，其他可取代訊息照契約處理。Current engineering identity collision 或必要 assessment 缺失則不同，必須整筆 rollback。

## Why

目前正式化雖重建支撐連接，部分自動辨識的舊連接失敗仍被帶入提交結果，使正確支撐繼續阻擋匯入。本案補足既有「正式化後必須原子重建下游結果」要求的明確錯誤類型及回歸驗收，恢復工程資料與問題清單的一致性。

## What Changes

- 明確涵蓋受影響 Strut／Brace 的 `WALER_CONTACT_FINALIZE_FAILED` 與 Strut 的 `BIM_BLOCK_WALER_FINALIZE_FAILED`；只有進入 ReevaluatedMemberSet 且舊診斷符合 ReplaceableDiagnosticSet 條件才取代。後者已在受控案例確認殘留，實際 BIM 路徑另以測試驗證。
- 保留無關構件、Waler-role 的整體 finalization failure、未能唯一歸屬及仍成立的連接問題；不擴充四種 Waler 自動診斷的直接取代清單。
- 增加實際 DXF 最小案例、Workflow／Review 投影、負向案例及人工決策重播驗證。
- 明定完整但仍非法、舊訊息 provenance 不唯一及工程重驗不完整是不同情況，不新增 partial-commit policy。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-waler-engineering-line-repair`：補強「正式化後必須原子重建下游結果」，明定構件正式連接失敗不得在原因已消失後殘留，並保留既有安全與生命週期要求。

## In Scope／Out of Scope

**In Scope**：圍令人工正式化／再次採用後，受影響 Strut／Brace 的上述既有連接診斷重建、來源歸屬、Review 投影與完成資格；同一人工決策在合法 replay、same-fingerprint Resume、exact source restore 的一致性；對應回歸測試。

**Out of Scope**：修改自動辨識演算法、圍令散線 change、幾何／高程／唯一連接門檻、擴大自動修復、一般選點編輯、新 UI 或保存 schema、全案診斷框架重構、已完成 Project／Solver 成果修改，以及其他尚未證實的錯誤代碼修補。

## Impact

- 主要影響 `dxf_import/waler_engineering_line_repair.py`；`review_workflow.py`、`source_exclusion.py` 與 `validation.py` 以既有入口做整合驗證，只在接入修補必要時局部調整。
- 重用現有 terminal relations、Brace verdict、immutable result 與 Workflow 原子提交；不新增套件或公開保存欄位。
- Architecture、Domain、Solver truth 不變；Workflow 既有重建契約不變，只補足實作與驗收。實作驗證後僅在有必要澄清時更新相關 Workflow 段落，不預先改寫長期文件。
- 目前工作樹已有其他變更；本 change 與 `revise-waler-loose-line-recognition` 分開，不覆寫其他修改。
- 無待使用者決定的行為問題。若修補需要放寬工程限制、修改來源辨識／schema 或清除無法歸屬的診斷，須先回報並修訂範圍。
- 若發現第三種疑似 stale code，先回報、補證據並修訂 planning，不順手加入 replacement scope。

## 本輪 planning 檢查範圍

本輪只修訂本 change 的 proposal、design、tasks 與 delta spec，執行 strict validation 及唯讀 planning consistency review。不執行 apply、production tests、implementation verification、主規格 sync 或 archive；任務文件中的實作與測試均是未執行的後續工作。只有 strict 通過且三個 scope、三種 outcome、來源歸屬與原子交易契約全部一致後，才可標記 `READY FOR APPLY`；該標記只表示 planning 就緒。

## Planning 狀態與一致性審閱

**READY FOR APPLY**（2026-11-03）。`openspec validate fix-waler-formalization-stale-member-diagnostics --strict` 通過；隨後唯讀對照四份 artifacts，以下 15 項 planning contract 一致，無 Blocking／待決工程問題。此結果只代表 planning 完成，不代表 production tests、implementation verification 或實作已完成；18 項後續任務均未勾選。

| 檢查 | 結果與對照位置 |
| --- | --- |
| 1. AffectedMemberSet 只決定重驗範圍 | PASS；design D1、spec 三 scope、task 2.1 |
| 2. ReevaluatedMemberSet 只含 complete assessments | PASS；design D1、spec 完整性規則、tasks 2.2～2.3 |
| 3. Complete-invalid 仍可屬 ReevaluatedMemberSet | PASS；design D1／D2、spec 完整 invalid scenario、task 3.3 |
| 4. ReplaceableDiagnosticSet 要有 complete assessment＋唯一 provenance／family | PASS；design D2、spec 四個必要條件、tasks 2.4～2.5 |
| 5. Affected 不等於 delete authority | PASS；design 流程、spec Affected incomplete scenario、tasks 2.1／2.5 |
| 6. Code 不作 ownership identity | PASS；design D2、spec producer／role scenario、task 2.4 |
| 7. Current valid 的可取代 stale failure 消失 | PASS；spec 完整成功／natural fixture scenarios、tasks 1.2／2.6 |
| 8. Complete-invalid 用 current reason 取代 stale reason | PASS；spec 完整 invalid scenario、tasks 2.6／3.3 |
| 9. Engineering assessment incomplete 整筆 integrity rollback | PASS；design D2／D3、spec Affected incomplete scenario、task 3.4 |
| 10. Old provenance ambiguous 不猜、不刪 | PASS；design D2、spec provenance scenario、tasks 2.7／3.3 |
| 11. 無關／Waler-role／unknown messages 原樣保留 | PASS；design D2、spec 有限 scope、task 2.7 |
| 12. 合法人工正式線可與 current blocker 一起提交 | PASS；design D3、spec 原子重建及完整 invalid scenarios、task 3.3 |
| 13. ProblemRecords／ReviewItems／can_import 使用同一 staged messages | PASS；design D3、spec 投影契約、task 3.1 |
| 14. Replay／Resume／restore 使用相同 replacement semantics | PASS；design D3、spec 重播 scenario、task 3.2 |
| 15. 無新 schema／handled flag／diagnostic persistence／UI filtering／全域刪除框架 | PASS；四份 artifacts 的 scope／LOCKED 邊界、task 4.5 |
