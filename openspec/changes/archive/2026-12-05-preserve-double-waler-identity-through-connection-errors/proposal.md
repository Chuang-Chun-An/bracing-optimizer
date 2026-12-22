# Proposal

## 閱讀導航

- **P0 現在必讀**：本文件「快速摘要」「現況與目標」「不變事項」；`specs/dxf-double-waler-settings/spec.md` 的「完整原同源雙圍令不得因連接側問題失去身分與工程線」；`specs/dxf-review-engineering-data-presentation/spec.md` 的「雙圍令關聯錯誤須投影至兩支成員」。
- **P1 實作前閱讀**：`design.md` D1～D4，以及主規格 `openspec/specs/dxf-double-waler-settings/spec.md` 的「人工新增須選擇既有圍令並保留工程邊界」「配對衍生權限須綁定完整來源及目前操作」「清單與詳細資訊須區別設定存在與共同配置資格」。
- **P2 需要時再讀**：`openspec/specs/dxf-review-engineering-data-presentation/spec.md` 的 ReviewItem 與預覽顯示 requirements；角撐辨識演算法、Solver 搜尋／評分、材料政策與 persistence schema 可先跳過，本次不修改。

## 快速摘要

- 2026-12-05 以目前程式重新辨識正常 Y05 第三層，已有 76 支正式角撐、76 筆角撐連接且沒有角撐 error；W7 為 `automatic/formal`、W8 為 `paired_face/formal`，兩支目前的 ReviewItem 都是 info。本次不得為了重現舊症狀而將正常資料標紅。
- 本 change 保留已由完整原 assembly、兩個 child subjects 與相同幾何證明的雙圍令身分及原組工程線，不讓只屬於連接側 W7 的角撐問題否定 W8。
- 只有目前有效且可追溯至 W7 的角撐／連接 blocker，才使 W7 直接紅、W8 以「伙伴連動」原因紅；成功單位的落選調查紀錄不構成 blocker。
- 錯誤案例的整組在 blocker 解除前不可完成匯入或共同計算；正常實圖與受控錯誤案例分別驗收，不強迫正常 Y05 出現兩支紅字。

## 現況與目標

| 面向 | 現況／歷史問題 | 目標 |
| --- | --- | --- |
| 正常 Y05 | 新角撐辨識已使 W7／W8 都具有正式工程線，角撐 error 為 0 | 保留 76 支正式角撐及其關係，不新增本 change 的紅字或 pair blocker |
| 真實連接錯誤 | 角撐 error 只掛在 CornerBrace；pair pending 仍可能以共用 handle 撤權 | 有 subject 證據的 W7 blocker 使 W7 直接紅、W8 伙伴連動紅；完整原組身分與工程線保留 |
| 調查紀錄 | 成功單位仍保留落選本體與原停止原因供追查 | 沿用當前非阻擋處置，不讓落選或舊紀錄重新污染圍令資格 |
| 完成與計算 | 顏色、工程線及完成資格來自不同投影 | 錯誤案例保留實際完成／計算阻擋；正常 pair 不因其他來源的全案問題被誤標 |

## 主要流程

1. 從原 auto assembly、兩個 split subjects、目前 configured pair 與幾何證據確認雙圍令身分。
2. 先讀目前角撐本體的有效／落選處置，再以實際關係與 child subject 證據判斷問題範圍；沒有 W8 引用本身不足以證明 W8 零連接。
3. 沒有 pair 相關 blocker 時保留正常狀態；有確定只影響 W7 的 blocker 時，保留角撐原 error 並投影為 W7 直接紅字。
4. 完整 proof 仍證明 W8 為無連接側時，保留其原組工程線，並以伙伴 W7 的原因顯示紅字；無法排除 W8 時顯示待釐清原因並保守阻擋。
5. 真實錯誤案例在 blocker 解除前維持不可完成／不可共同計算；修正後重算恢復。正常 Y05 不因歷史案例或落選紀錄被強制標紅。

## 不變事項

- CornerBrace 本體、Waler／Strut relationship、Terminal、Ownership 等既有辨識規則與 error severity 不變。
- 沿用目前本體選擇及模板路由的有效證據：成功單位的落選只供調查；若當前政策允許省略端部／Ownership，未執行不等於連接失敗，也不等於已證明沒有連接。
- 不把 pending 當成已完成的 forbidden point，不虛構或刪除任何連接。
- 兩支均有正式關係、關係確實可能落在無連接側、來源／subjects 不完整或工程線 proof 不成立時，仍依既有安全規則阻擋。
- Main 驗證、完成匯入與 Solver 共同計算仍要求目前工程資料完整；不改 scoring、搜尋參數、材料政策或候選數量。
- 不新增 persistence 欄位，不保存衍生顏色、有效判定或伙伴錯誤快取。

## Why

歷史 Y05 第三層 W7／W8 案例曾暴露角撐 error 未投影至 Waler、pair pending 又可能連鎖撤銷 W8 工程線的問題。後續角撐本體選擇與圖塊模板已修正正常實圖的角撐錯誤，本 change 因此改以「保全正常實圖＋受控真實錯誤」驗收既定的直接／伙伴錯誤語意，不再把歷史症狀描述成目前正常輸入的必然結果。

## What Changes

### In Scope

- 對完整原同源 auto assembly，分開判斷「雙圍令身分／原組工程線 proof」與「目前連接及禁止點是否完整」。
- 只屬於有連接側的 CornerBrace／支撐／斜撐 blocker，不得單靠共同 root handle 撤回無連接側的原組工程線。
- 將直接連接 blocker 投影至有連接的 Waler 為 error，並將同一 blocker 以伙伴連動原因投影至另一支 Waler。
- 在清單、詳細資訊及預覽中區分直接 error、伙伴連動 error、雙圍令身分及共同計算資格。
- 加入目前正常 Y05、可追溯的 W7-only 錯誤、成功單位落選、模板當地連接失敗及一般 synthetic cases 的 regression coverage；解除、改配、來源不完整及真正歧義仍有反例。

### Out of Scope

- 不降低 CornerBrace error，不修改 CornerBrace recognition／repair 算法。
- 不允許工程資料未完成的群組進入正式匯入或 Solver。
- 不修改人工跨來源 pair 的獨立工程線要求，也不把本次原組例外擴張為一般借權。
- 不修改單支 Waler 的既有錯誤顯示規則，不新增通用任意關係圖的錯誤傳播框架。
- 不修改 Solver、Project schema、Review persistence 或輸出格式。
- 不實作其他角撐 change 的端部省略／效能方案，也不要求其先完成；本次只按 apply 當時已啟用的辨識政策消費當前證據。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-double-waler-settings`：完整原同源 pair 在連接側有 blocker 時仍保留雙圍令身分與經原組證明的工程線；阻擋原因改由連接／禁止點完整性表達，不誤報無連接側工程線失效。
- `dxf-review-engineering-data-presentation`：CornerBrace／連接 error 須投影到直接受影響的 Waler，並以不同原因投影到其雙圍令伙伴，讓兩支均顯示紅字但不虛構伙伴的直接連接。

## Impact

- **DXF/Application projection**：`dxf_import/waler_pair_projection.py`、`double_waler_contact_refresh.py`、`waler_pair_view.py` 及 Waler connection facts／permission scope 的 subject-level 判定。
- **Review problem projection**：`dxf_import/validation.py` 的 component-oriented ReviewItem projection，以及 `dialog.py` 使用的 member severity／preview rendering。
- **測試**：雙圍令 permission、pair projection/view、Waler connection facts、ReviewItem／preview 顯示與 Y05 fixture regression。
- **Architecture**：沿用現有 Infrastructure/DXF facts → Application contract → Presentation projection；不修改 Architecture、Solver 或 persistence truth。Domain truth 補充為「身分成立不等於目前可完成／可計算」。

## 尚未決定事項

無產品行為 open question。`design.md` D1～D3 定義共用的 immutable assessment 與影響投影；D6 定義正常實圖／受控錯誤的雙軌驗收。Apply 必須重新保存當時 source／code hashes 與完整 pair assessment；2026-12-05 的辨識重跑及既有 focused tests 不代替新功能的實作驗證。若現有證據只能定位 root、無法區分兩 child，保留未解與阻擋，不另創連接容差或重新定義角撐辨識。
