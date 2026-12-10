# Proposal：從未解決 Waler 來源指定 CAD 工程線

## 閱讀導航

- **P0／現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」、「不變事項」；用來確認產品行為與本次邊界。
- **P1／實作前閱讀**：`design.md` 的 D1～D5 與「Planning Review／調查證據」；`specs/dxf-waler-engineering-line-repair/spec.md` 的目標資格、CAD request 綁定、提交與失敗情境。
- **P2／需要時再讀**：`specs/paused-dxf-review-source-relink/spec.md`，只在處理存檔、重開、`EXACT_MATCH` 或 changed-content recovery 時閱讀。
- **可先跳過**：Solver、材料最佳化、一般 source exclusion、CornerBrace repair 與自動 Waler recognition tolerance 的其他規格；本 change 不修改這些規則。

## 快速摘要

- 將既有「從 CAD 指定工程線」入口擴充到**尚未形成 Waler、且沒有任何既有 Waler subject 佔用**的有效來源。
- 同一入口依目前 exact source 狀態決定更新既有 repair-eligible Waler，或在 staged result 建立一支 Waler；不提供 create／replace 選項。
- CAD 回傳必須帶可驗證的 repair request 身分與 generation；目前選取或 APP session 不得直接認領任意 TEMP event。
- 新線採用後，沿用既有圍令正式化原則重新計算相關連接、診斷與 ReviewItems；重建完整但仍有工程錯誤時，提交新結果並維持 `can_import == false`。
- 來源事實、標高 owner 或 subject occupancy 不完整時拒絕 source-create；不得以人工線猜寬度、材料、標高、來源 membership 或 Solver 資料。

## 現況與目標

| | 現況（Before） | 目標（After） |
|---|---|---|
| 可選目標 | 必須先有可選的 Waler／Strut／Brace member | 既有 repair-eligible Waler 與合格 unresolved Waler root source 使用同一入口 |
| 未解決來源 | 沒有 member 時只能回 CAD 改圖重讀或排除 | source facts 完整且零 subject 佔用時，可由 CAD 線在 staged result 建立一支 Waler |
| CAD 事件綁定 | ADDWALER event 沒有 repair target、session 或 generation；下一個 Waler event 可能被目前選取認領 | event 必須回帶目前 repair request 的 `request_id`／generation，並由 APP 的 source-bound target 驗證 |
| 連接與錯誤 | 既有 member 正式化會重建受影響關係；source-create 尚無正式流程 | update 與 create 共用完整 topology、connection、diagnostic、ReviewItem 重建 |
| Resume／Relink | 已有 member 與 narrow loose-LINE replay 有部分支援 | source-created decision 依 exact source 與目前 facts 安全重播；changed content 不靜默轉移 authority |

本 change 中的 **Waler subject 佔用**，是指 exact root source 已被任何可持久辨識的 Waler 工程 subject 使用，包括 visible member、hidden split parent、split child／leaf、orphan 或 requires-review split intent、manual override、double-Waler subject、lineage-owned／conflicting catalogue record、非 root 或不可用的 elevation owner及其他衝突紀錄。單純保存 qualified source geometry 的 catalogue entry 與同一 pristine root 的 active elevation fact是baseline supporting facts，不自行構成競合member；只有「看不到visible Waler」仍不等於可以source-create。

## 主要流程

1. 使用者選擇既有 repair-eligible Waler，或 active、未排除、完整 root source 且零 durable Waler subject 佔用的 unresolved Waler source。
2. APP 建立 source-bound target snapshot，並建立一次性 CAD repair request；request 綁定 exact source、base revision、source fingerprint、session 與 generation。
3. 使用者在 CAD 指定 Waler WCS 線。LSP 只把幾何與 request 身分帶回，不宣告 DXF source membership。
4. APP 驗證 event 的 purpose、role、request、generation 與目前 target；讀線只形成短生命 draft，不建立 live member。
5. 使用者在同一正式化入口明確採用。Workflow plan 在隔離 result 中解析唯一既有 member，或以完整 source baseline facts 建立一支 Waler。
6. 系統以新 formal engineering／contact line 重算相關 Strut／Brace terminal topology、connections、candidate points、associations、double-support eligibility、contact review、Brace baseline、diagnostics 與 ReviewItems。
7. commit 重驗 revision、fingerprint、request adoption、subject occupancy、source facts 與 staged equality。完整性失敗時零副作用；重建完整但仍有目前工程 blocker 時提交新結果並顯示新錯誤。
8. 已排除來源須先完成「復原此來源」，再重新選取並建立新的 CAD request；復原本身不建立 Waler、不保留舊 draft。

## 不變事項

- 「一個來源就是一支構件」只適用於本次 pristine unresolved root source-create；既有 split-member repair 行為維持不變。
- 不新增拆分來源、合併來源、改綁來源、自動選擇 split child 或 create／replace 選項。
- CAD 線只定義 formal engineering／contact line，不證明原始 DXF entity membership，也不推測寬度、材料、標高、方向之外的工程資料或 Solver 資料。
- Dialog 不直接建立或修改正式構件；Workflow plan／commit 仍是唯一 live Review transaction boundary。
- current engineering blocker 與 mutation integrity failure 分開處理：前者可隨完整新結果提交，後者整筆拒絕。
- 不修改 Solver scoring、Candidate Count、Beam Width、Random Seed、搜尋階段、工程合法性、Jack 約束或材料比例政策。

## Why

部分 Waler 來源會因 DXF 幾何或辨識錯誤而完全沒有形成構件，但匯入又要求先建立完整連接關係。現有修補工具只能修改已辨識 member，造成這類案件只能回 CAD 修改整份來源後重讀。將既有正式化交易延伸到安全且未被其他 subject 佔用的 exact source，可讓使用者在原檢查流程內修正線、重建連接並繼續處理新的檢查錯誤。

## What Changes

- 擴充 Waler 工程線修補目標，納入 active、未排除、完整且零 durable Waler subject 佔用的 unresolved root source。
- 以 source occupancy resolver 取代「目前沒有 visible Waler」的簡化判斷；hidden、split、orphan、manual、requires-review 與衝突 subject 都會阻止 source-create。
- 將 CAD bridge 擴充為 request-envelope handshake；repair event 必須能證明它屬於目前 APP session 的目前 generation。
- 讓 update 與 source-create 共用 baseline resolver、正式化、完整 downstream rebuild、diagnostic replacement、atomic commit 與 persistence contract。
- 對 source facts、elevation owner 或 baseline metadata 不足的來源明確拒絕，不建立猜測或半完成 Waler。
- 沿用 `SourceManualOverride` 保存 exact-source formalization intent；same-fingerprint／`EXACT_MATCH` 安全重播，changed-content 只產生 `requires_review`／`disabled` disposition。

## In Scope

- `dxf_import` 的 source target／subject occupancy、Waler baseline、repair plan／commit、完整重建與 Review projection。
- `cad_builder.lsp`、CAD event reader／watcher 與 Dialog 的 repair request handshake。
- 既有 `SourceManualOverride` capture、serialize、hydrate、same-fingerprint replay 與 recovery disposition。
- 對 source-create、split／hidden／orphan、stale CAD event、標高與持久化生命週期的測試。

## Out of Scope

- 修改自動 Waler recognition、source grouping 或 contact-face engineering tolerance。
- 讓不完整 HATCH／MLINE／INSERT 等來源以猜測 baseline 建立 Waler；只有 baseline resolver 能完整證明的來源才合格。
- 修改 source exclusion／restore 的既有交易語意、建立新 persistence schema migration，或重構整體 Review architecture。
- Solver、設計材料、Waler split／double-Waler 功能本身的行為變更。

## Capabilities

### Modified Capabilities

- `dxf-waler-engineering-line-repair`：將既有 member-based Waler 正式化擴充到合格 unresolved root source，並定義 subject occupancy、CAD request 綁定、baseline completeness、完整重建、提交與回滾行為。
- `paused-dxf-review-source-relink`：補充 source-created formalization decision 在存檔、重開、`EXACT_MATCH` 與 changed-content recovery 時的保留、重建、拒絕與 disposition。

### New Capabilities

- 無。本次延伸兩個既有 capability，不建立語意重疊的新 capability。

## Impact

- **Infrastructure／CAD bridge**：`cad_builder.lsp` 與 CAD event contract 新增 repair purpose、request identity 與 generation；既有一般 add／update／cancel 事件仍保留原主畫面路徑。
- **Application workflow**：新增 source-bound target、subject occupancy signature、baseline resolver 與 staged source-create／update plan；commit 增加 request、revision、fingerprint、occupancy 與 staged equality guard。
- **Presentation**：既有入口接受 unresolved source，保存短生命 request／CAD draft，顯示明確採用與失效原因；不建立工程 member。
- **Persistence**：沿用現有 `SourceManualOverride` 欄位與 `review_state_version == 2`；目前 workspace 的 project schema 是 6，本 change 不新增欄位或 migration。
- **Diagnostics／Review state**：完整替換受影響 producer 的舊 diagnostics；目前合法 blockers 可隨新 state 提交並維持 `can_import == false`。
- **Architecture／Domain／Solver**：沿用既有責任方向，不改 Architecture、Domain hard rules 或 Solver truth。實作完成後只有 Workflow 長期文件預期需要更新。

## Planning Review 狀態

本 proposal 已納入 code investigation 結果；詳細證據、狀態表與 Stop Gates 見 `design.md` 與 `tasks.md`。本 change 目前停在 Planning Review，尚未 Apply。
