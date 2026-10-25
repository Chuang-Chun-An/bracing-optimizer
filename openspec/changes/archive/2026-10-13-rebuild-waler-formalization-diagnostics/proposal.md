# 圍令正式化診斷重建提案

## 閱讀導航

- **P0／現在必讀**：本文件「快速摘要」、「現況與目標」、「主要流程」與「不變事項」；先確認本案同時處理受限的 legacy message disposition 與 current-state rebuild，兩者不得互相取代。
- **P0／現在必讀**：`specs/dxf-waler-engineering-line-repair/spec.md` 的兩個 MODIFIED Requirements；特別注意「合法 Review blocker」與「mutation integrity failure」的不同結果。
- **P0／現在必讀**：`design.md` 的「白箱確認」、「Decision 1～5」與「TD-1 已決策：A2」；目前 production 尚無人工正式線專用的 structured terminal topology rebuild 路徑，實作須依已核准的共用 pure core＋automatic／manual adapters 方案進行。
- **P1／實作前閱讀**：`openspec/specs/dxf-waler-contact-face-recognition/spec.md` 的 unique-first 與人工正式化 scenarios，以及 `openspec/specs/dxf-waler-engineering-line-repair/spec.md` 的人工 authority／replay requirements。
- **P2／需要時再讀**：只有修改 overlap 或 Resume／Recovery 驗證時才讀 `openspec/specs/dxf-waler-overlap-diagnostics/spec.md`、`openspec/specs/paused-dxf-review-source-relink/spec.md`。

可先跳過 Solver、材料配置、Project schema、DXF export及一般自動 Waler envelope 辨識；本 change 不修改這些行為。

## 快速摘要

- 現行人工正式化可把 Waler 設為 `formal/manual_repair`，但含有 Waler與related member handles的舊 `WALER_CONTACT_FACE_*` 訊息因exact tuple不相等而可能殘留。
- 修正分成兩部分：受限的legacy disposition只淘汰已被人工authority取代的舊Waler outcome；current-state rebuild則依人工線重新建立仍有效的terminal、connection、association及其診斷。
- 四個allowlisted code不是無條件刪除清單；只有`role == "waler"`、可唯一歸屬exact target Waler且cause被人工線取代的訊息可解除。member terminal producer即使使用相同code也必須保留或重建。
- 人工正式線是該exact Waler最高幾何authority。後續automatic recognition可建立fresh baseline，但不得重選接觸面、否決或覆寫已通過重驗的人工結果。
- 白箱確認目前selection path未更新`Strut.terminal_topology`；TD-1已選A2：抽出中性的pure terminal relation core，由automatic與manual adapters共用，且manual adapter不得進入automatic face selection。

## 現況與目標

本案所稱「legacy message disposition」是對正式化前已存在、且人工路徑不會再次呼叫其automatic producer的舊訊息做受限處置；「current-state rebuild」則是以人工正式線與目前active facts重新建立衍生工程狀態及仍成立的診斷。

| 面向 | Before | After |
| --- | --- | --- |
| 舊接觸面訊息 | 只在整筆`source_handles`完全等於target identity時移除；帶related member context時可能殘留 | 依code、role、exact Waler subject與producer cause受限處置，不以任意handle交集刪除 |
| Current diagnostics | 幾何式connection／association會重算，但部分舊contact訊息直接沿用 | 舊Waler outcome與由目前facts新產生的member／relationship diagnostics分流管理 |
| Structured topology | Recognition建立`Strut.terminal_topology`；人工selection path未清除或重建該欄位 | 依A2抽出中性pure terminal relation core；automatic adapter保持既有結果，manual adapter以人工線重建且不自動選面 |
| Failure semantics | 「validation失敗」可能被誤解為任何blocking message都取消正式化 | integrity failure整筆不提交；合法current blocker可隨人工正式線提交並使`can_import == false` |
| Authority | Replay已有manual覆蓋fresh automatic結果的行為，但本change未明確鎖定 | 合法manual decision最後套用且為最高authority；automatic outcome不得覆寫人工線 |

## 主要流程

```text
使用者以候選點或 CAD 線採用正式圍令
  → 驗證 exact subject、revision、fingerprint與人工線
  → 在 staged WCS result建立 manual_repair formal contact line
  → 經manual adapter把人工線交給共用pure terminal relation core
  → 重建 structured terminal topology及幾何連接，不進入automatic face selection
  → 由目前facts產生connection／association／terminal diagnostics
  → 對不再重跑producer的舊Waler envelope/contact messages做受限legacy disposition
  → 從同一staged result建立ProblemRecords、ReviewItems、confirmations與can_import
  → integrity全部通過後commit；合法Review blocker可保留並阻止完成匯入
```

## 不變事項

- 人工正式線只授權exact Waler source identity；不合併、拆分、刪除或改派其他Waler。
- 人工formal contact face不得替competing terminal identities選winner，也不解除overlap competition。
- `source_handles`與`member_ids`維持既有identity／ownership contract；不得為清除訊息而改寫欄位。
- 不改automatic contact-face unique-first precedence、recognition tolerance、候選資格、材料規則或Solver行為。
- Candidate與CAD只允許provenance差異；相同人工線必須使用相同重建與診斷契約。
- Changed-content compatible recovery仍不得靜默轉移manual authority；只有same-fingerprint／exact-source且重驗成功的decision可重播。
- 不新增Project／Review persistence schema；Presentation只顯示Workflow提交後snapshot。

## Why

使用者成功完成圍令正式化後，Review仍可能保留只對舊automatic contact-face outcome成立的blocking warning。現有exact tuple清除器無法處理同時帶有目標Waler與related member context的訊息，而人工selection path也沒有重建structured terminal topology，造成formal geometry、terminal facts與diagnostics可能不一致。

## What Changes

- 明定legacy message disposition與current-state diagnostic rebuild的責任邊界；前者不得冒充後者。
- 對四個allowlisted codes建立producer／cause contract：Waler-role automatic envelope/contact outcome可在唯一歸屬且cause被取代時解除；member-role terminal problem不可因同code被清除。
- 明定人工正式化後必須依A2重建structured terminal topology：抽出中性pure terminal relation core，由automatic／manual adapters共用；人工線不偽裝成envelope，也不進入automatic face selection。
- 明定mutation integrity failure會拒絕整筆提交；重建後合法存在的Review blocker則隨formal result提交並維持匯入阻擋。
- 鎖定manual-over-automatic authority：fresh recognition之後須重播合法manual decision，automatic結果不得重新選面或覆寫人工線。
- 更新candidate／CAD、interactive commit、same-fingerprint replay、exact source restore及Y29 S1／W5的驗證範圍。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-waler-engineering-line-repair`：補強人工正式化後legacy Waler diagnostic disposition、current-state structured rebuild、failure分類及manual authority優先權。

## In Scope

- `formalize_waler_engineering_line()`及`DXFReviewWorkflow` plan／commit的staged mutation contract。
- 四種allowlisted Waler diagnostic的所有producer與cause分類。
- 受人工Waler影響的Strut／Brace structured terminal topology、幾何連接及current diagnostics一致性。
- ProblemRecords、ReviewItems、confirmation invalidation及`can_import`由同一staged result投影。
- Candidate、CAD、same-fingerprint manual replay、exact source restore與fresh-recognition replay後的manual authority。
- Synthetic、workflow及Y29第一層S1／W5回歸驗證。

## Out of Scope

- 修改automatic envelope／contact-face recognition、topology recovery、source grouping或identity winner規則。
- 以完整`DXFImporter.convert()`作為interactive formalization的捷徑。
- 修改diagnostic中文文案、severity、code catalog或一般UI layout；顯示補強屬於`enrich-dxf-review-diagnostic-details`。
- 修改`ValidationMessage.source_handles`／`member_ids`shape或新增diagnostic sidecar。
- Changed-content recovery中轉移manual authority。
- Project schema、persistence migration、Solver、材料政策與匯出格式。

## Architecture／Domain／Solver／Workflow 影響

- **Architecture**：沿用`DXF Presentation → DXFReviewWorkflow → pure Review／recognition operations → models`；不新增反向依賴。
- **Domain**：不改既有engineering rule；補齊formal contact face、structured topology與diagnostic truth一致性的實作缺口。
- **Solver**：無變更。
- **Workflow**：維持plan／commit原子性。`docs/WORKFLOW.md`目前仍以「複合handles保留」描述舊行為；只有implementation完成且驗證後才更新長期文件。

## Impact

- 預期程式範圍：`dxf_import/waler_engineering_line_repair.py`、`dxf_import/candidate_points.py`、`dxf_import/review_workflow.py`，以及為A2最小抽取共用pure terminal relation core與automatic adapter所需的`dxf_import/waler_contact_face.py`／`dxf_import/recognition.py`。
- 預期測試範圍：Waler repair、Review workflow、contact-face recognition、source exclusion／recovery、contact adjustment與Y29 fixture tests。
- 相鄰change：`enrich-dxf-review-diagnostic-details`已鎖定顯示與message identity；本change只允許formalization mutation後canonical message existence改變，存活message欄位不得改寫。
- 無breaking API、第三方dependency、durable migration或Solver regression scope。

## 已決策事項與Apply安全閘門

- **TD-1已決策為A2**：抽出不依賴envelope語意的中性pure terminal relation core；既有automatic adapter把source-supported envelope／provisional facts轉為中性輸入，manual adapter則以人工contact line建立同一輸入。兩者共用terminal candidate、tolerances、unique／competing identity與Brace axis-extension規則。
- Manual adapter不得把人工線偽裝成`WalerEnvelopeFacts`、不得呼叫`resolve_waler_contact_faces()`、不得替competing identity選winner；automatic adapter在抽取前後必須保持既有observable result等價。
- Implementation仍須先以characterization tests鎖定automatic baseline及A2輸入／輸出契約。若證據顯示無法在不改automatic規則的前提下完成A2，必須停止並回報Spec／code衝突；不得由實作者自行改採獨立manual resolver或擴張scope。
- Y29 W5在fresh recognition已可能是`formal/automatic`；fixture regression應建立受控舊狀態，不得改寫automatic recognition來製造案例。
