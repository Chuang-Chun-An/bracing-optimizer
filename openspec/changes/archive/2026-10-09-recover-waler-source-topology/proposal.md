# 圍令來源拓撲復原提案

## 閱讀導航

- **P0 現在必讀**：本文件「快速摘要」、「現況與目標」、「主要流程」、「In Scope／Out of Scope」。
- **P0 現在必讀**：`specs/dxf-waler-source-topology-recovery/spec.md` 的「來源範圍內的唯一完整 envelope」、「有限缺口閉合」、「正式 fixtures 的既有 Waler source outcomes」與「Same-fingerprint Resume 必須保留有效人工正式化」Requirements。
- **P0 現在必讀**：`specs/dxf-waler-contact-face-recognition/spec.md` 的「復原後 envelope 進入既有接觸面流程」Requirement。
- **P1 實作前閱讀**：`design.md` 的 Decision 1～4、7、8，以及現行 `openspec/specs/dxf-waler-contact-face-recognition/spec.md` 中「Waler 來源辨識必須保留完整構件 envelope」。
- **P1 實作前閱讀**：現行 `openspec/specs/bim-block-member-recognition/spec.md` 中「Other roles remain outside BIM member path」，確認本 change 是 Waler 專用路徑，不借用 Strut 語意。
- **P2 需要時再讀**：修改 HATCH 時才閱讀 `dxf-rc-waler-hatch-recognition`；實作Task 3.4時閱讀 `dxf-waler-engineering-line-repair`。Solver、材料分段與 Project persistence 規格可先跳過。

## 快速摘要

- 現行一般 Waler 可先由平行線得到候選軸，但 envelope 端部只接受數值上完全相接的拓撲；圖面上看似正常的微小缺口會使候選停在 `WALER_ENVELOPE_UNRESOLVED`。
- 新增 Waler 專用的「來源拓撲復原」：在同一來源範圍內，以完整幾何建立候選外框，只在存在唯一合法 envelope 時閉合每個 `<= 5.0 mm` 的微小缺口。
- HATCH、MLINE、精確閉合外框仍保有較高 authority；復原不跨來源、不修改原始 DXF，也不把 Strut／Brace 位置當成 Waler 外框證據。
- 復原成功後沿用既有 envelope、正交寬度、支撐側及接觸面 finalization；多解、較大缺口或來源幾何不足時仍保守維持 ambiguous／unresolved。
- Y29 第一層 W3（open `LWPOLYLINE`）、W4、W6 與 W7（`LINE` 群組）是必要 regression cases；`Y29_test.dxf` 是不同圖面，不得被當成相同 fixture 或覆寫。
- production integration 前必須逐一比對 Y05、Y1A、`Y29_test.dxf`、`y29第一層.dxf` 的所有 Waler source outcomes。Characterization 發現 W4、W6 也會由 `unresolved` 轉為 `topology-recovered`，使用者已明確接受；此後若 W3／W4／W6／W7 以外任何來源改變，仍必須停止並交由使用者決定。
- same-fingerprint Resume 若保存了仍有效的 `manual_repair`，保留人工正式化結果；若本次重新辨識顯示該來源現已可自動辨識，Review 同時顯示非阻擋提示，不以自動結果覆寫人工決定。

## 現況與目標

「來源範圍」是同一個 Waler recognition subject 可合法使用的原始幾何集合，例如單一 polyline、單一 root `INSERT` 展開後的幾何，或既有 grouping 已建立且保留 exact handles 的 LINE group。

| 面向 | Before | After |
| --- | --- | --- |
| 微小端點缺口 | 平行 rail 候選可成立，但 connector graph 以 `1e-6 mm` 數值精度要求端點完全重合，因而無法證明完整 envelope | 在同一來源範圍內先建立完整外框假設，唯一合法假設可用具名的 `5.0 mm` Waler topology-recovery boundary 補足拓撲證明 |
| 整體性 | 一般 LINE／POLYLINE 主要由局部平行線對進入 envelope extraction | 先評估 whole-source／whole-group evidence，再讓局部平行線維持最後相容 fallback |
| BIM／Block | Waler 不得走 Strut BIM whole-root path，僅有窄幅的既有 component-envelope adapter | root `INSERT` 可走獨立、role-correct 的 Waler source-topology recovery，但不取得 Strut centerline 或 Waler-bounded-corridor 語意 |
| 安全失敗 | 缺口即 unresolved；若直接放寬共用 tolerance，可能把鄰近線誤接 | 只有唯一、完整、來源內且不衝突的 envelope 才可復原；否則明確保留 unresolved／ambiguous |
| 下游接觸面 | 只接受現行可靠 envelope facts | 接受精確或合法復原的同一種 envelope facts，後續支撐側、contact face、width 與 material 規則不變 |

## 主要流程

```text
Waler exact source scope
  → HATCH／MLINE／精確閉合外框等既有高 authority 路徑
  → 若尚未建立唯一 envelope，產生 whole-source envelope hypotheses
  → 僅在每個必要缺口 <= 5.0 mm 且唯一完整解成立時建立復原 facts
  → 否則保留 ambiguous／unresolved；不得以較低層局部 pair 猜測
  → 將可靠 envelope facts 交給既有正交寬度與 contact-face finalization
  → Review／diagnostics／Project completion 沿用既有 staged workflow
```

## 不變事項

- 不修改原始 DXF，不移動或覆寫來源端點；虛擬閉合只作為 recognition evidence。
- 不放寬 `NUMERICAL_GEOMETRY_PRECISION_MM`、`endpoint_tolerance_mm` 或其他角色的共用 tolerance。
- Strut／Brace 只在 envelope 已成立後提供既有支撐側與接觸面 evidence，不得反向生成 Waler envelope。
- 不改變 HATCH RC material precedence、MLINE provenance、source exclusion／restore、fingerprint safety 或 confirmation lifecycle。
- same-fingerprint Resume 中仍有效的既有人工圍令正式化保持優先；新增的只是「此來源現已可自動辨識」Review 提示，不把 topology-recovered 自動結果靜默覆寫成正式結果。
- 不改變 Project schema、Solver input、Waler Solver、材料合法性或評分。

## Why

Y29 第一層 W3 與 W7 的來源幾何已能形成正常的平行 rail 候選，但分別因約 `0.2475 mm` 與 `1.5 mm` 的端點缺口無法通過完整 envelope 拓撲驗證。單純放寬共用連接容差會影響所有幾何關係，因此需要一個只作用於 Waler exact source scope、以唯一完整外框為前提的保守復原流程。

## What Changes

- 新增 Waler source-topology recovery authority tier，適用於一般 `LINE` group、open／closed `LWPOLYLINE` 與 Waler-role root `INSERT` 的來源內幾何。
- 新增具名 `waler_topology_recovery_gap_mm = 5.0` recognition boundary；每個必要虛擬閉合距離 `<= 5.0 mm` 才可參與復原，且不得取代數值精度常數或共用 endpoint tolerance。
- 以 whole-source evidence 產生、去重並驗證 envelope hypotheses；只有唯一完整、無衝突的 component envelope 才可自動採用。
- 保留 authority order：既有可靠 HATCH／MLINE／精確閉合來源優先，source-topology recovery 次之，一般局部 parallel-pair 僅作相容 fallback；較高層存在多解時不得降級猜測。
- 復原 outcome 保留 exact source handles、原始 evidence segments、虛擬閉合位置與距離，並以 deterministic provenance 進入 Review diagnostics。
- 將復原成功的 envelope 交給既有 `WalerEnvelopeFacts`、正交 `source_width` 與 contact-face finalization，不建立第二套支撐側規則。
- 新增 Y29 第一層 W3／W4／W6／W7 及邊界、歧義、順序不變性 regression tests；既有 Y1A、Y05、`Y29_test.dxf`、HATCH、MLINE 與人工修補結果必須維持。
- 新增四份正式圖面的全 Waler source characterization gate，逐一記錄修改前後 classification，並列出每個 `unresolved → topology-recovered` source 的 exact handles 與 closure distances；目前明確接受的集合為 W3／W4／W6／W7，任何集合外變化均須停止實作並回報。
- 明定已保存且仍有效的 `manual_repair` 在 same-fingerprint Resume 中優先於新自動辨識結果；Review 必須指出該來源現已具備自動辨識能力，但不得因此覆寫人工正式化工程線。

## Capabilities

### New Capabilities

- `dxf-waler-source-topology-recovery`：定義 Waler 如何在 exact source scope 內，以 authority order、whole-source completeness 與有限微小缺口閉合建立唯一可靠 envelope。

### Modified Capabilities

- `dxf-waler-contact-face-recognition`：明確把合法拓撲復原產生的 envelope facts 納入現有完整 envelope、正交寬度與 downstream contact-face contract，同時維持 Waler 自身來源證據與接觸側證據分離。

## In Scope

- `dxf_import` 中 Waler source grouping 後、contact-face finalization 前的 automatic recognition／envelope characterization。
- 一般 LINE／LWPOLYLINE 及 Waler-role root `INSERT` 的 role-correct whole-source topology recovery。
- 復原 provenance、blocking diagnostics 與 DXF Review 顯示所需資料。
- Y29 第一層 W3 source `19C7DB`、W4 sources `16A3E5`、`19C45E`、`19C493`、`19C619`、W6 sources `16A3E7`、`16AA74`、`19C33B`、`19C33C`，以及 W7 sources `16AA71`、`16AA72`、`16AA73`、`19C33A` 的回歸驗證。
- Y05、Y1A、`Y29_test.dxf`、`y29第一層.dxf` 所有 Waler source 的 before／after characterization，以及 W3／W4／W6／W7 accepted-set change gate。
- same-fingerprint Resume 中有效 `manual_repair` 的 replay precedence 與「現已可自動辨識」Review 提示。

## Out of Scope

- 修改 Strut、Brace、Joist、CornerBrace 或 Column 的 BIM／一般辨識規則。
- 使用 Strut／Brace terminal、連續壁、drawing centroid 或其他構件位置補造 Waler 外框。
- 自動修復任意複雜 Block、把一個來源拆成多支 Waler，或對多解來源任選 winner。
- 修改 HATCH boundary recognition、人工工程線本身的建立／編輯 UI、原始 DXF、Project persistence 或 Solver；本 change 只增加 replay precedence 與既有 Review 中的狀態提示。
- 把 `Y29_test.dxf` 與 `y29第一層.dxf` 合併、替換或共用預期結果。

## Architecture／Domain／Workflow 影響

- **Architecture**：沿用 `dxf_import` 子系統既有 geometry → recognition → validation／Review 分層，不修改整體 layer dependency；pure topology recovery 應位於 geometry／recognition 邊界，UI 不推導規則。
- **Domain**：新增的是 DXF Recognition Engineering Policy／recognition tuning，不是核心 Waler 材料或 Solver hard constraint。完成實作後若此分類成為長期 truth，更新 `docs/DOMAIN.md` 的 DXF boundary 說明。
- **Solver**：無變更。
- **Workflow**：沿用既有 staged Review、blocking diagnostics、source exclusion／restore 與 completed import contract；不新增 persistence schema。

## Impact

- 主要受影響程式：`dxf_import/waler_contact_face.py`、`dxf_import/recognition.py`、`dxf_import/source_exclusion.py`、`dxf_import/waler_engineering_line_repair.py`，以及必要時 `dxf_import/models.py`、`dxf_import/importer.py` 與既有 Review projection。
- 主要受影響測試：`tests/test_dxf_waler_contact_face_recognition.py`，並加入 `y29第一層.dxf` 的獨立 production fixture regression；不得以 `Y29_test.dxf` 代替。
- 無外部 API 或第三方 dependency 變更；預期不需 Project schema migration。

## 已決定事項與重新評估條件

- `5.0 mm` 是本 change 的明確 recognition boundary；它仍遠小於既有 `50 mm endpoint_tolerance_mm`，且只能用於本 capability 明列的外框 corner junction。Characterization 已確認並由使用者接受 W3／W4／W6／W7；若再發現此集合以外任何正式來源 outcome 改變，必須停止並回報，不得因結果看似合理而自行接受。
- same-fingerprint Resume 採「保留有效人工正式化」：重新辨識可產生自動 envelope facts 與 Review 提示，但不得覆寫已保存、exact-source-matched 且通過目前幾何驗證的 `manual_repair`。fingerprint 不符、來源被排除、identity 不唯一或人工幾何驗證失敗時，仍依既有安全契約停用或標記需要檢查。
- 若 Waler-role root `INSERT` 的內部 detail 使「唯一 outer envelope」無法在既有 component scope contract 下定義，該來源本 change 內保持 ambiguous／unresolved；不得為了通過單一 fixture 擴張成完整 Strut BIM 演算法。
