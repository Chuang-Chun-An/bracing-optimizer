# Proposal

## 閱讀導航

- **P0 現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」與「In Scope／Out of Scope」。
- **P0 現在必讀**：[dxf-corner-brace-occluded-rail-recognition delta](specs/dxf-corner-brace-occluded-rail-recognition/spec.md) 的「有限關係必須以唯一最近接觸位置判定」。
- **P1 實作前閱讀**：[design.md](design.md) 的 D1–D5、D8，以及 `gate-corner-brace-by-visible-body-length` design 的 D2、D5。
- **P1 實作前閱讀**：[dxf-double-waler-recognition 主規格](../../specs/dxf-double-waler-recognition/spec.md) 的「兩支實體圍令」與 [dxf-waler-splitting 主規格](../../specs/dxf-waler-splitting/spec.md) 的穩定子構件身分；它們用來避免把近側／遠側雙圍令誤合併。
- **P2 需要時再讀**：人工修補、Resume／persistence 與 Solver specs 可先跳過；本 change 不修改其 target、schema 或計算政策。Y05 H350、RailTrack maximality 與 Body selection 亦不屬本 change。

## 快速摘要

- Y05 第三層 60 支 H300 的 Admission 已各自找到正確圍令位置，但後段只用共同 source handles 回查，因而把雙圍令近側與遠側同時找回並全部判成 unresolved。
- 自動角撐關係改以「最近且唯一的有限圍令接觸位置」判定；接觸位置是角撐軸與合法圍令有限工程線形成的實際位置，不是任選一個 handle。
- 同一位置上、scope 相容且有限範圍確實覆蓋該接觸的重疊線可共同作證；不同平行位置的雙圍令仍分開，只有最近位置可被採用。
- Admission 保存所選接觸位置及全部來源，Formalization 只驗證同一位置；位置消失、scope 改變或最近位置不唯一時維持 unresolved。
- Current Waler／Strut facts 完整後，系統才以 admission 通過的 Bodies 原子地計算 Terminal／Ownership 與正式候選；前段停止的 Body 仍保留證據，但不再參與 Ownership 競爭。
- 不改 Body、width、visible-length、Terminal、Ownership、600 mm 外延、人工 target、persistence、Solver 或材料規則。

## 現況與目標

「接觸位置」是 CornerBrace 軸線與一支合法有限 Waler 工程線的實際交點及其工程 scope。多條有限線可以在同一位置提供相同證據，例如 `[0,5000]` 與 `[2000,7000]` 在重疊區共同覆蓋角撐接觸點；這不表示所有相同 source 的圍令都相同。

| | Before | After |
| --- | --- | --- |
| 雙圍令 | Admission 量到其中一支，但只保存共同 source handles；Formalization 回查到近側與遠側兩支而失敗 | 依角撐端部沿既有有限關係量測，選最近且唯一的接觸位置；近側與遠側因位置不同而保持分離 |
| 同位置重疊線 | 不同 source identity 一律形成多組 relationships | scope 相容、同一有限工程位置且各自覆蓋接觸點者，合成一個接觸位置群，全部來源留在 provenance |
| 後段驗證 | 以較粗的 source handles 重新尋找 Waler | 驗證 Admission 已選定的接觸位置；可由該位置上的其他合法重疊線繼續證明，不改找另一位置 |
| 失敗行為 | 同 source 的雙圍令固定產生 `waler_match_count=2` | 接觸位置為零、多個最近位置並列、位置失效或 scope 不相容時維持 completion-blocking unresolved |

## 主要流程

```text
active finite Walers
  → 依既有有限交點、scope 與 600 mm 外延規則建立接觸
  → 將同一工程位置的重疊有限證據分成接觸位置群
  → 以角撐 Waler 端選出唯一最近位置
  → 與唯一 Strut 關係完成既有 admission hard gates
  → 只以 admitted Bodies 計算 Terminal／Contour／Ownership
  → 保存位置、交點及全部 Waler 來源
  → Formalization 驗證同一位置後建立 formal CornerBrace
```

若兩個不同位置同樣最近，或原選位置已無任何 current active 合法證據，流程停止為 unresolved；不得以 handle、member ID、輸入順序、浮點微差、proximity fallback 或 first-match 選擇。

## 不變事項

- Body hypotheses、selected physical supports、centerline、width、visible union、slenderness、Terminal、Contour、Ownership及 Body winner 不變。
- Ownership winner政策不變；只有完成 current-facts admission 的 Body 可作為 host／competitor，全部 raw source geometry 與來源索引仍保留。
- 每端最多 `600.0 mm` 的既有連接恢復與 visible-length 公式中的 `600.0 mm` 扣除不變。
- 雙圍令仍是兩支真實工程構件；近側與遠側不得因共享 source handles、root 或 parent 而合併。
- 人工 `reference_template`、`body_relationship_selection`、Waler split／repair target 仍須依其既有契約唯一指向工程 target；本 change 不以位置群放寬人工 target。
- 不新增 Project／Review persistence schema、persistent cache、cross-operation registry、Y05 handle 特例或名義 H300 規則。

## Why

目前 CornerBrace Admission 與 Formalization 對 Waler 使用不同精度的 identity：前者已量到一條具體工程線，後者卻只用 source handles 回查。Y05 第三層因此有 60 支幾何、Body、Terminal 與 Ownership 都已成立的 H300，在雙圍令來源投影後被誤判為多關係而無法正式化。

同時，產品規則只需要可靠確認角撐接觸的圍令位置；同一位置上的重疊有限線不應因內部來源表示不同而製造假多解。現在需要讓 Admission、Formalization 與 diagnostics 共用同一個 operation-local 接觸位置 truth。

## What Changes

### In Scope

- CornerBrace finite relationship 先依既有幾何與 scope 建立 Waler 接觸，再把同一有限工程位置的重疊證據分組。
- 在不同 Waler 接觸位置中，只允許角撐 Waler 端唯一最近的位置進入 relationship；等距多解保持 unresolved。
- Admission evidence 保存接觸位置 identity、有限交點、所有貢獻 Waler subjects／source handles及 deterministic ordering。
- Formalization、structured diagnostics 與 automatic result 使用同一接觸位置，不再以 source handles 重新列舉另一個 winner。
- CornerBrace root 的 early phase 只保存可延後計算的幾何與來源；current Waler／Strut facts 完整後，依序完成 admission、admitted-only Terminal／Ownership、candidate projection 與 Formalization，並以同一批 current facts 原子更新結果。
- 前段停止的 Body 不得作為 Ownership host／competitor；其 structured stop evidence、raw supports、source handles、原 subject／elevation與 deterministic ordering仍須保存。
- 補齊雙圍令近／遠側、部分有限重疊、反向線、同位置不同長度、scope 不相容、位置失效及順序不變性的 focused tests。
- 以目前 Y05 第三層資料驗證 60 支 H300；逐支比較 Body、width、centerline、visible-length、Terminal、Ownership、formal relationship 與 diagnostics。

### Out of Scope

- H350 RailTrack valid-window maximality、outer principal-support Body selection及其他 16 支 correctness 問題。
- 改變 Waler recognition、雙圍令拆分、Waler source dedup、全域 Waler identity 或重疊圍令產品合併規則。
- 改變 Strut relationship identity；Strut 仍須符合既有唯一 current relationship。
- 修改人工修補、source exclusion、Resume、saved corpus、DXF、golden、Project schema或 Review schema。
- 修改 visible-length、Terminal、Ownership winner、diagnostic blocker、Solver、材料或效能政策。
- 以 importer role 的中途狀態提早決定 CornerBrace elevation／scope，或把 late recomputation 擴張為跨operation cache。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-corner-brace-occluded-rail-recognition`：把 CornerBrace 的 Waler relationship 唯一性由 raw source identity 數量，改為唯一最近的有限接觸位置；同位置重疊證據共同作證，位置不同仍保持多解／最近位置判定。

## Impact

- **受影響程式**：`dxf_import/corner_brace_recognition.py` 的 finite member／relationship 與 contact grouping、`dxf_import/corner_brace_activation.py` 的 deferred root activation／current Waler evidence handoff、`dxf_import/recognition.py` 的 late admission／Ownership／formalization resolver，以及直接對應的 CornerBrace focused tests。
- **可能使用的既有 identity**：`dxf_import/waler_identity.py` 的 durable Waler subject 只作 contributor provenance 與雙圍令分離證據；它不再單獨決定 CornerBrace 接觸位置群數量。
- **Architecture**：沿用 DXF recognition 的 pure evidence → operation-local admission → formalization 流程，不改 layer 或 dependency direction。
- **Domain／Workflow／Solver**：CornerBrace relationship 的 automatic recognition engineering policy 改變；Project Domain、Solver 與 Review transaction／persistence truth不變。實作驗證完成後需更新 `docs/ARCHITECTURE.md` 中 CornerBrace admission／formalization的長期描述；`docs/DOMAIN.md` 不需新增材料或 Solver 規則。
- **相容性**：沒有 schema migration。舊 saved/manual target 繼續依原 exact target 契約驗證，不由新位置群自動改配。

## 尚未決定事項與重新評估條件

沒有尚未決定的產品政策。若實作發現 formal CornerBrace 的既有 downstream consumer 必須永久保存單一 Waler member ID，且無法以當次接觸位置與既有 Strut–Waler connection安全重建，應停止實作並回報具體 consumer；不得任選 contributor、擴張 persistence schema或放寬人工 target。
