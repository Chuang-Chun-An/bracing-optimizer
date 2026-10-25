# DXF Review 診斷清晰化提案

## 閱讀導航

- **P0／現在必讀**：先讀本文件「快速摘要」、「現況與目標」、「不變事項」與「Apply 前提」，確認改的是診斷表達，且 `source_handles`／`member_ids` 必須逐筆保持不變。
- **P0／現在必讀**：再讀 `specs/dxf-review-engineering-data-presentation/spec.md` 的全部 ADDED Requirements，確認診斷內容、單位、欄名、嚴重度與 identity invariant。
- **P0／現在必讀**：雙路支撐畫面另讀 `specs/dxf-double-support-recognition/spec.md` 的 ADDED Requirement，確認不顯示內部 code、`start` 或 `end`。
- **P1／實作前閱讀**：讀 `design.md` Decision 1～7，特別是 Decision 2 的 identity contract、Decision 3 的 REUSE／RECOMPUTE 分流，以及 Decision 4 對 code-specific context 的禁止擴張條件。
- **P2／需要時再讀**：只有修改圍令重疊文案或測試時，才讀 `openspec/specs/dxf-waler-overlap-diagnostics/spec.md`。

可先跳過 Solver、材料、Project schema、匯出與各構件幾何辨識規格；本 change 不修改那些工程流程。`dxf-waler-contact-face-recognition` 也只在實作圍令證據文字時按需閱讀，不需先通讀。

## Change 狀態

2026-10-10 查核結果：舊版 `clarify-dxf-review-diagnostics` 已封存於 `openspec/changes/archive/2026-10-06-clarify-dxf-review-diagnostics/`。為避免 active change 與歷史 archive 同名，本 change 已改名為 `enrich-dxf-review-diagnostic-details`；歷史 archive 保持不動。

## 快速摘要

- 現行 DXF Review 已有繁體中文診斷投影，但部分 warning 省略實際候選構件、採用結果或單位，角撐不同失敗原因也混用近似文案。
- 本 change 讓警告先說明「發生什麼、影響什麼、要檢查什麼」，優先重用既有 candidate outcome、terminal topology、association result 與 producer message；需要幾何細節時，只呼叫既有 recognition／application helper 產生唯讀 display projection。
- 「辨識警告」與雙路支撐詳細資料不得再直接顯示 `DUPLICATED_COMPONENT`、diagnostic code、`start`／`end` 等內部識別字；問題明細欄名統一為「類型」。
- 托梁未連接的驗證總覽將與主問題清單同樣呈現為 warning，不再出現同一問題一處警告、一處錯誤的視覺衝突。
- 所有 severity、diagnostic code、blocking truth、recognition、association、repair、匯入條件及持久化資料都維持不變。
- 本 change 前後，每一筆 `ValidationMessage.source_handles` 與 `ValidationMessage.member_ids` 必須完全相同；不得把候選、競爭、暫採或被忽略構件加入這兩個 identity／ownership 欄位。
- 本 change 不建立通用 `DiagnosticDisplayContext`。legacy Strut 的精確端點與 producer-time 歷史距離排序若無法安全重建，只能保守顯示；日後確有需求時另案評估最小、code-specific、runtime-only context。

## 現況與目標

| 面向 | Before | After |
| --- | --- | --- |
| 支撐／斜撐端點歧義 | 只顯示「同時符合多支圍令」，warning 情境看不出候選與目前採用結果 | 列出端別、候選圍令與 warning 路徑的目前採用結果；blocking 路徑明確說明尚未建立正式連接 |
| 中間柱多解 | 顯示通用「符合多個支撐關聯」，看不到候選或暫採結果 | 列出候選支撐，並以中文說明目前暫採的單支關聯及需確認事項 |
| 角撐關聯 | 找不到候選與多組候選可能都被描述為「無法唯一確認」；零長度、孔位與實測長度原因不夠具體 | 分開表達「找不到」、「多組候選」、「哪一構件零長度」、「孔位超界」與「實測長度無效」 |
| 候選端點距離 | 數值沒有單位 | 一律顯示 `mm` |
| 右側辨識警告 | 可能顯示 `DUPLICATED_COMPONENT` | 顯示可理解的繁體中文辨識註記，未知 token 使用安全中文 fallback |
| 問題明細欄名 | 欄名為「代碼」，內容卻是「端點連接問題」等中文類型 | 欄名統一為「類型」；不新增原始 diagnostic code 入口 |
| 托梁總覽 | 主問題清單是 warning，驗證總覽卻顯示 error | 兩處皆為 warning，且匯入阻擋條件維持不變 |
| 雙路支撐詳細資料 | 可能顯示 `start`／`end` 與 diagnostic code | 改用「起點／終點」及白話原因，保留候選圍令定位但隱藏內部 code |

## 主要流程

```text
Recognition／association／repair 產生既有 structured diagnostic truth
  → 優先從既有 outcome／topology／association／producer message 讀取顯示資訊
  → 必要時用相同 geometry、tolerances 與既有 helper 重算唯讀 display projection
  → 若 producer-time 歷史事實仍不可重建，保守顯示，不建立通用 sidecar
  → 共用診斷投影產生中文類型、白話說明與安全定位資訊
  → 全部問題清單、構件問題明細、辨識註記與驗證總覽一致顯示
  → 雙路支撐視窗以自己的 canonical candidate outcome 顯示同樣清楚的中文提示
  → severity、blocking、Review state 與正式工程資料完全不變
```

## 不變事項

- 不改變任何 warning／error／critical 的既有 severity，也不改變 `DXFImportResult.can_import`、匯入按鈕 gating 或完成前確認。
- 不修改 Waler、Strut、Brace、Column、Beam、CornerBrace 或雙路支撐的辨識、連接、關聯、合法性與 accepted outcome。
- 不依顯示文字反向推導 identity、候選 winner、source exclusion、manual repair 或 confirmation。
- 不增刪或改寫任何診斷的 `source_handles` 與 `member_ids`；這兩個欄位仍分別服務來源 identity／比對與問題 ownership，不承載顯示用候選集合。
- 不新增 Project row、Solver input、export、Project schema 或 persistence migration。
- 不修改 Solver scoring、搜尋參數、材料政策或工程硬限制。

## Why

目前同一份 DXF 警告在部分畫面會遺失候選構件、採用結果或單位，甚至以不同嚴重度色彩呈現；另有 UI 直接露出內部代碼。這使使用者無法只靠 Review 畫面判斷應檢查的構件與問題，也削弱既有「白話中文診斷」規格的效果。

## What Changes

- 補強 warning 顯示 contract：所有可取得的正式構件 ID、候選／競爭對象、端別、採用結果、量測值與單位都必須保留，且不得以通用文案抹除關鍵差異。
- 明定顯示補強不得修改 `source_handles` 或 `member_ids`；候選、競爭、暫採與忽略對象只能來自既有 candidate outcome、terminal topology、association result、producer message，或既有 helper 的唯讀重算結果。
- 中間柱候選使用既有 `column_association_options()`、`ambiguous_column_repair_options()`、`plan_column_association_repair()`；authoritative Strut 距離／投影與 Corner Brace 初始連接原因也必須從既有 helper 取得，formatter 不自行複製幾何規則。
- Waler adopted／ignored evidence 重用 producer 已保存的 message 與目前正式 contact face／authority；overlap 只允許針對 current active facts 產生顯示投影，不重建或重新解釋歷史 winner。
- 針對端點圍令歧義與中間柱多解，區分「warning 且已暫採」與「blocking 且未建立正式結果」；兩者不得使用造成相反理解的同一句話。
- 細分角撐連接 warning 的無候選、多候選、零長度、孔位超界與實測長度無效原因，並在可取得時指出相關構件。
- 候選端點至圍令距離固定顯示 `mm`。
- 右側「辨識警告」改用安全中文投影，不再直接顯示大寫底線 token；選取項目明細的欄名由「代碼」改為「類型」。
- 托梁未連接的驗證總覽改為 warning，與 canonical diagnostic severity 一致。
- 雙路支撐狀態、摘要與詳細原因統一使用繁體中文操作語言，不顯示 raw diagnostic code 或英文端別。
- 新增逐類 warning projection、跨畫面一致性、severity／blocking 不變與無資料副作用測試。
- 對既有 90-code catalog 列出本案影響範圍，並以 completeness test 鎖定分類互斥、總數不變、formatter 完整及預定的單一分類移動。

## 90-code 影響摘要

- 維持 `FORMATTER_DESCRIPTION_CODES`、但修改 formatter：`AMBIGUOUS_WALER_CONNECTION`、`AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION`、`AMBIGUOUS_COMPONENT_ASSOCIATION`、`WALER_COMPETING_SIDE_EVIDENCE_IGNORED`。
- 由 `PRESERVE_MESSAGE_CODES` 移至 `FORMATTER_DESCRIPTION_CODES`：`CORNER_BRACE_CONNECTION_INVALID`；formatter 只在既有該 code 診斷存在時，消費從既有 Corner Brace initial connection evaluation helper 抽出的 typed display projection，其他同 code producer 情境採安全 fallback。
- 維持 `PRESERVE_MESSAGE_CODES`、只修正 producer 顯示文字：`CANDIDATE_ENDPOINT_NOT_NEAR_WALER`（補 `mm`）。
- 不改 90-code 分類或 problem formatter：`DUPLICATED_COMPONENT` 只新增右側辨識 warning token 的中文投影；`BEAM_NOT_ASSOCIATED` 只修正驗證總覽採用 canonical warning severity。
- 目前既有的 `WALER_TOPOLOGY_RECOVERED` 與 `WALER_MANUAL_REPAIR_PRESERVED_AUTO_RECOGNIZABLE` 維持 `PRESERVE_MESSAGE_CODES`；它們不是本 change 新增的 code，也不在本案換類。
- 不新增或刪除 diagnostic code；`DXF_REVIEW_DIAGNOSTIC_CODES` 仍須正好 90 個且三個分類互斥。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-review-engineering-data-presentation`：補充 DXF Review warning 的必要資訊、欄名、辨識註記、單位及驗證總覽一致性要求。
- `dxf-double-support-recognition`：補充雙路支撐狀態、警告摘要與詳細原因不得暴露內部 code／英文端別的可讀性要求。

## In Scope

- DXF Review「全部問題清單」與選取構件「問題／處理建議」的 warning 類型與說明。
- `ValidationMessage` producer 已知可取得、但目前在投影中遺失的端別、候選構件、採用結果、原因、數值與單位。
- `source_handles` identity contract、`member_ids` ownership contract、現有結構可用性盤點，以及 REUSE_EXISTING_DATA／RECOMPUTE_WITH_EXISTING_HELPER 分流。
- 既有 90-code description-source 分類與 catalog completeness test 的最小更新。
- 右側辨識資料的「辨識警告」文字、選取問題明細欄名，以及驗證總覽的 warning severity projection。
- 雙路支撐設定視窗的狀態、警告摘要與詳細原因文字。
- 對應的 presentation／validation／producer focused tests 與 diagnostic catalog completeness tests。

## Out of Scope

- 新增、刪除或改變任何 diagnostic code 的工程語意／severity，或把 warning 升級為 blocking error；僅允許 proposal 已列出的 description-source catalog 移動。
- 修改構件辨識、端點連接、Column／Beam association、CornerBrace pairing、Waler overlap 或 double-support qualification 規則。
- 新增通用國際化框架、翻譯檔、可切換語系或 diagnostic history UI。
- 大幅重構 `dxf_import/validation.py`、`dialog.py` 或各 recognition producer。
- 修改 persistence schema、Project schema、Solver、匯出格式或原始 DXF。

## Architecture／Domain／Solver／Workflow 影響

- **Architecture**：沿用 `Recognition／Review operations → DXFReviewWorkflow → Presentation`。Structured diagnostic 仍是唯一真相，UI 只消費唯讀投影；不修改 Architecture。
- **Domain**：不改工程實體或工程限制；本 change 是 Presentation-facing diagnostic contract。
- **Solver**：無變更。
- **Workflow**：不改 Review transaction、Pause／Resume、source exclusion、confirmation 或 completion semantics；只修正既有畫面的可見投影，因此不預期更新 `docs/WORKFLOW.md`。

## Impact

- 主要程式：`dxf_import/validation.py`、`dxf_import/dialog.py`、`dxf_import/candidate_points.py`、`dxf_import/waler_contact_adjustment.py`、`dxf_import/support_pairing.py`；不得為本案修改既有 `ValidationMessage.source_handles`／`member_ids` 內容，也不得新增 durable schema。
- 主要測試：`tests/test_dxf_review_items.py`、`tests/test_dxf_input.py`、`tests/test_double_support.py`、`tests/test_dxf_waler_contact_adjustment.py`，以及直接覆蓋 Column／Beam association 與 candidate-point validation 的既有測試。
- 無外部 API、第三方 dependency、Project migration 或 Solver regression scope。

## Apply 前提

- 白箱查證已解除原先的通用 sidecar gate：authoritative Strut topology、Strut competing Waler identities、Waler producer message、目前 contact face／authority 及 legacy Strut candidate／adopted Waler 可直接重用；中間柱、authoritative Strut 距離／投影、Corner Brace initial connection evaluation 與 current active overlap 可由既有 helper 安全重算。
- 所有重算都必須使用原辨識相同的 authoritative geometry、effective `GeometryTolerances` 與既有 recognition／application helper，只產生 display projection；若無法取得相同 context，必須保守顯示，不得另選 winner、提交 formal result、覆蓋人工決定或解析任意 message 取得 identity。
- Corner Brace 只補強已存在的 `CORNER_BRACE_CONNECTION_INVALID` 顯示，不得因呼叫 evaluation helper 而新增、刪除或重排診斷。所有診斷的 `(severity, code, role, source_handles, member_ids)` 與訊息序列必須在 change 前後完全相同。
- legacy Strut exact terminal 與 producer-time historical distance ranking 是目前唯一可能真正不可重建的資料；本 change 不實作 context，也不建立跨 DXF pipeline 的通用 `DiagnosticDisplayContext`。若未來產品要求一定呈現這兩項歷史事實，須另案證明需求並設計最小 code-specific context。

## 尚未決定事項與重新評估條件

- 本案不提供 raw diagnostic code UI。若維運需求未來要求使用者可複製技術代碼，應另立 change 定義權限、位置與使用情境，不得在本次順便加入。
- 若實作證明既有 helper 無法在相同 geometry／tolerances 下 deterministic 重現某項必要顯示事實，該項立即退回保守文案；不得據此擴張成通用 sidecar。只有 legacy Strut 的精確端點或歷史距離排名可另提 code-specific context。
