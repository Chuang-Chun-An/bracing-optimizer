# Proposal：將 CAD 來源工程線修補擴充至 Strut／Brace

## 閱讀導航

- **P0 現在必讀（4 項）**：本文件的「快速摘要」、「現況與目標」、「主要流程」、「不變事項」。
- **P1 實作前閱讀**：`design.md` 的 D1「共用 transaction」、D2「exact source／occupancy」、D3「最小建立基線」、D4「完整重算」、D6「保存與 replay」；`specs/dxf-source-engineering-line-repair/spec.md` 全文。
- **P2 需要時再讀**：修改保存／恢復時讀 `specs/paused-dxf-review-source-relink/spec.md`；修改 Brace 連接時讀 `openspec/specs/brace-axis-waler-extension/spec.md`；修改 Waler contact face 時讀 `openspec/specs/dxf-waler-engineering-line-repair/spec.md`。
- **可以先跳過**：Solver、材料最佳化、Project conversion、CornerBrace 專用修補與其他 DXF recognition specs；本 change 不修改那些規則。

## 快速摘要

- Waler 已能對「辨識失敗且沒有既有構件」的來源從 CAD 指定工程線；Strut／Brace 目前只能修改已辨識的構件。
- 本 change 讓 Waler／Strut／Brace 共用同一個來源修補入口。exact source 沒有 owner 時建立一支構件，只有一個 owner 時更新，多重或部分占用時拒絕。
- CAD 線是修補後工程線的 authority；原始 LINE、INSERT、nested INSERT、MLINE、HATCH、polyline 或多 handle 幾何只保留來源 provenance，不限制是否能建立。
- 採用後立即建立或更新一支可在 Review 中繼續修改的 member，並完整重算。是否取得 formal connection、是否 import-ready 分別由目前連接判定與 validation 決定。
- Project schema 維持 6、Review state version 維持 2；保存以 role＋exact source 為 authority，member ID 只作顯示。

## 現況與目標

| | 現況（Before） | 目標（After） |
|---|---|---|
| 待修復來源 | Waler 可 source-create；Strut／Brace 必須先有已辨識 member | Waler／Strut／Brace 都可從同一入口指定 CAD 線 |
| 建立條件 | 規劃曾假設 elevation、width、catalogue baseline 必須先完整 | 只要求 role、exact source、current fingerprint、無衝突 occupancy 與合法 CAD 線 |
| 原始 entity type | Waler source-create 只允許嚴格 top-level LINE | source repair 不以 LINE／Block／HATCH／Polyline 等類型限制建立 |
| 採用結果 | 來源辨識失敗時可能沒有構件可繼續修改 | 採用後立即建立／更新一支 Review member，即使仍有 blocking errors |
| 診斷 | 舊 recognition error 可能留在來源上 | 被 CAD 線取代的舊幾何辨識錯誤移除；完整重算產生目前錯誤 |
| 保存身分 | Waler 有專用 formalized flag | 三角色保存一個 canonical adoption intent；role＋exact source 是 authority |
| 流程數量 | Waler source-create 與一般 member edit 有不同 orchestration | update／create 共用 plan、full rebuild、commit、replay 與 exclusion／restore |

本 change 使用以下既有語意邊界，避免把「member 已建立」誤寫成「工程已完成」：

- **Review member**：存在於目前 Review collection，可被選取、修改、保存與重算。
- **Manual engineering line adopted**：使用者已採用 Waler contact face 或 Strut／Brace center axis。
- **Formal connection**：Strut／Brace 的連接已依既有工程規則完整成立；Brace 對應既有 `has_formal_connection` 語意。
- **Import-ready**：所有 completion-blocking errors 已排除，`can_import == true`，才可轉成 Project rows 並進入後續 Solver 流程。

## 主要流程

```text
選取 Waler／Strut／Brace ReviewItem
  -> 解析 role＋canonical exact source
  -> occupancy：0 個 owner=create；1 個 exact owner=update；其他=reject
  -> 啟動同一個 source-bound CAD request
  -> 使用者畫一條 WCS 工程線並明確採用
  -> staged 建立／更新一支構件
  -> 只移除 producer ledger 證明被人工線取代的舊幾何辨識錯誤
  -> 完整重算 terminal／contact／connections／relations／diagnostics
  -> atomic commit
  -> 構件立即留在 Review；新錯誤阻止匯入但不撤銷構件
```

來源若已被排除，使用者必須先按「復原」才可指定。取消、stale request、占用改變或 staged failure 都不得修改 live Review。

## 不變事項

- 一個 repair target 只形成一支 Waler、Strut 或 Brace；多 owner、跨角色或部分 handle overlap 一律拒絕。既有 Double Waler child 不被 source-create 合併或取代。
- Waler CAD 線仍代表 contact face；Strut／Brace CAD 線代表中心軸。
- Brace 只有在完整重算得到兩端唯一且不同的 Waler 時才具有 formal connection；否則保留人工軸線與 Review member，但維持 unresolved／blocking。
- source-created Strut／Brace 不從失敗來源猜 elevation、width、material、Waler winner、方向或 terminal result。
- member ID 不是持久化 authority；暫停／恢復與 relink 依 role＋exact source 重建，顯示編號可依目前結果重新配置。
- 既有已可修補 Waler 的 contact-face、正式化、重建、保存、replay 與 error replacement 結果維持；本 change 另擴充人工 source-repair 的 source-create eligibility，使非 LINE 來源也能建立 Review member。Automatic Waler recognition 的 entity-type 規則不變。
- 不修改 Solver scoring、工程限制、Project conversion、CornerBrace 專用 repair或一般 recognition 規則。

## Why

DXF 匯入失敗時，部分 Strut／Brace 來源無法取消後在主畫面重畫，因為匯入流程必須保留來源身分並重新建立完整連接。現在缺少從 unresolved exact source 直接指定 CAD 工程線的工具，使用者只能回到 CAD 修改原圖並整份重讀。

既有 Waler source repair 已證明 source-bound request、staged plan、atomic commit 與 replay 的基本模式。本 change 將該模式泛化，並沿用既有構件正式化原則：人工線取代舊幾何辨識，接著重新計算所有相關連接，以目前結果顯示新的錯誤。

## What Changes

- 新增 Waler／Strut／Brace 共用的 source engineering-line repair target、occupancy、plan與commit contract。
- exact source 沒有 owner 時 staged 建立一支構件；唯一 exact owner 時更新該構件；多重、跨角色或部分占用時拒絕。
- source-create 不依原始 DXF entity type、source catalogue member、elevation、width或material完整度決定能否建立。
- CAD 線取代來源的舊幾何辨識 authority；採用後完整重算connections、associations、double support、CornerBrace attachment、duplicates、diagnostics、ReviewItems與confirmations。
- 採用後即保留 Review member；新的 blocking error 使 `can_import == false`，但不回滾成功的人工線決策，也不得轉入 Project rows 或 Solver input。
- 先建立 diagnostic producer／consumer ledger；只有現有 structured identity 能證明 producer、role、exact source 與 issue category 的舊 recognition issue 才可移除。證據不足時停止 Apply，不得改用 message、文字關鍵字、code 前綴、display ID 或 source-wide filter。
- 新增共用 durable adoption intent，保存exact source與WCS endpoints；沿用Project schema 6與Review state version 2。
- same-fingerprint resume、EXACT_MATCH relink、source exclusion／restore走同一 canonical replay；changed-content不自動轉移authority。
- Dialog與CAD bridge泛化既有Waler state machine，維持單一入口且不顯示create／replace選項。

## In Scope

- `dxf_import` 共用repair target、exact-source occupancy、role policy、staged member factory、full rebuild、diagnostic replacement、plan／commit與replay。
- Strut／Brace source-created Review member、unknown／blank初始工程資料與目前diagnostics。
- Waler／Strut／Brace共用CAD request envelope、Dialog request／draft／adoption／revoke生命週期。
- `SourceManualOverride` canonical adoption intent、legacy Waler hydrate normalization、pause／resume、EXACT_MATCH、changed-content classification與exclusion／restore。
- 既有Waler source repair與一般Waler／Strut／Brace member CAD edit的regression coverage。
- Y29 unresolved Brace source `642` 類型的Block recognition failure regression：可採用CAD線建立Brace；只有ledger可證明已被人工線取代的舊recognition errors移除，新elevation與可可靠判定的connection errors保留。

## Out of Scope

- CornerBrace從CAD指定來源工程線。
- 改寫自動recognition，使所有失敗Block、HATCH、MLINE或Polyline自動成功。
- 從失敗來源或鄰近構件推測width、material、elevation、Waler winner或terminal result。
- 修改Brace `<= 600 mm`延伸邊界、正式兩端規則、Solver scoring、材料配置或Project conversion。
- 將member display ID提升為持久化工程身分。
- 為Strut／Brace建立角色專用request、plan、commit、save、replay或restore捷徑。

## Capabilities

### New Capabilities

- `dxf-source-engineering-line-repair`：定義Waler／Strut／Brace共用的來源綁定CAD工程線修補、建立／更新、完整重算、錯誤替換、原子提交與排除／復原行為。

### Modified Capabilities

- `paused-dxf-review-source-relink`：保存並恢復三角色的canonical source engineering-line adoption intent，維持schema 6／Review state 2，並依current exact source重建而非保存member ID或舊connection。

## Impact

- **Presentation**：`dxf_import/dialog.py` 將Waler專用source request／draft泛化為一份三角色共用state machine。
- **DXF workflow**：`dxf_import/review_workflow.py` 提供共用target、plan、full rebuild與atomic commit；existing edit與source repair收斂至同一重算operation。
- **DXF models／validation**：source-created Strut／Brace可作為Review member在工程資料尚未完整時存在；現有`ValidationMessage`只有`code`、`role`、`source_handles`與`member_ids`，沒有通用producer欄位，因此實作必須先建立producer ledger，必要時補足operation-local structured origin，再依可證明的producer scope替換；current validation仍決定`can_import`。
- **CAD infrastructure**：既有source-bound envelope擴充role allowlist，不新增角色專用CAD命令。
- **Persistence／recovery**：`SourceManualOverride`增加optional canonical intent；Project schema 6與Review state version 2不變。
- **Tests**：增加source kind無限制、occupancy、incomplete Review member、diagnostic producer ownership、高程不足時不誤報確定零連接、Project／Solver邊界、Y29 `642`、rebuild等價、rollback、resume／relink／exclusion／restore與legacy Waler regression。
- **Architecture／Domain／Solver**：不預期修改Architecture、Domain或Solver truth；實作完成後只更新`docs/WORKFLOW.md`的來源修補與保存流程。

## 已確認決策與重新評估條件

本change沒有待決產品問題。Apply 必須依 design 與 tasks 的 Stop Gate A／B／C 逐段通過；任一 gate 未通過即維持 change 未完成。若實作發現ReviewItem無法提供完整exact source、diagnostic缺少可證明的producer identity、current workflow無法容納帶blocking error的Review member，或Review state 2無法在不放寬壞資料檢查下加入optional intent，必須停止Apply並回到OpenSpec；不得以限制entity type、預設工程資料、文字篩選diagnostic或新增平行路徑繞過。
