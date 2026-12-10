## 閱讀導航

- **P0 現在必讀**：R8、design D1/D2、visible-finite-support R6/R7；核心演算法不在本 delta 重設。
- **P1 實作前閱讀**：tasks 2–5；既有 main spec R1–R7/R9 與已封存 Change 2 的完整 B–D 驗收。
- **P2 需要時再讀**：exact ranking／physical proof namespace 調查可先跳過；既有 fixtures、assertions、failure logs 保留。

## MODIFIED Requirements

### Requirement: R8 新核心不得進入正式recognition或改持久輸出

Canonical core SHALL保持 isolated 可驗證能力；完整 same-scope proof 本身 MUST NOT啟用正式 caller。`integrate-corner-brace-visible-support-review-compatibility` 的 Stage E 人工／高程／Resume gates、Stage F producer／逐項 canonical oracle gates 及正式接線授權完成前，正式 Importer／Workflow 所有入口、proved 與 fallback 均 MUST繼續 legacy，canonical calls 為0。

完成上述 gates 後，正式 caller SHALL僅以當次實際完整 proved、active、auto-only 且有限來源可完整追溯的 root 消費本 core；protected／pending／excluded／unknown／不完整 proof 或正常 unsupported 輸入 MUST整 root fallback。所有合法 hypotheses、selected-only frame、有限 terminal／outside continuation、ownership 反證與來源 coverage MUST遵守 R1–R7；physical target 與 legacy mapping SHALL另依 visible-finite-support R6，不得把 computed edge ID 或單一 carrier 當人工 authority。

正式 source geometry／catalogue、原 binary64 provenance 及其他 roles 預設 helper 行為 SHALL保持。Canonical 派生 body／relationships／ambiguity／diagnostics SHALL逐項符合核准工程 expected。Fallback依原legacy geometry／fragments／RailTracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships及原body evidence；R7只授權以完整structured證明決定候選consolidation的duplicate warning emission，不授權canonical identity合併、刪BODY_UNRESOLVED／競爭／ownership證據或搬owner。無足夠structured證明 SHALL保留原證據及原warning並停止producer驗收，不按code／root／handles刪除。人工／pending／excluded／elevation／confirmation SHALL由既有 Workflow state 及唯一相容性證明管理，automatic 不得覆蓋、清除或猜配。

不得新增 public feature flag／UI、schema、persistent cache 或跨 root 機制。Project／Review payload 的欄位與版本 MUST保持；既有 signature 欄位可按核准 physical payload 契約變更內容，不得另加 persistent alias。Canonical bundle／view／scope records 與 runtime policy/context guards MUST NOT流入 Project／Review／debug serializer。Debug 僅能由既有出口投影 structured consolidation events，不新增 persistent registry。Core failure MUST保留錯誤並停止 staged 採用，不能以 broad exception fallback 掩蓋。

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 正式 recognize 處理完整 proof、unknown、protected 或無 context root，且整合 gates／接線尚未完成
- **THEN** canonical core 呼叫次數 MUST為0；原 candidate arguments 與正式結果 SHALL不變

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 使用既有 Project／Review serializer、cached／disk Resume 或 source exclusion／restore
- **THEN** 原人工 record 與數值 SHALL保留；新派生結果只可在當前 proof、政策及 context 驗證後採用，不得新增 schema、persistent policy marker／target alias 或繞過 fingerprint gate

#### Scenario: Core異常與legacy隔離
- **WHEN** 尚未接線或當次屬 legacy fallback，且 core 函式被 fault injection 或 bundle 無法建立
- **THEN** 正式 legacy 入口 MUST不呼叫 core，原幾何結果／exceptions SHALL不變；診斷僅能有核准 producer 變化，core correctness 失敗仍須停止相應 Stage

#### Scenario: 通過整合才允許正式caller
- **WHEN** E/F／core correctness gates 均完成、接線獲准且當次 root 實際 proved
- **THEN** 正式 caller SHALL使用已驗 core 與完整 provenance，不再要求全正式入口 calls=0；非 proved roots 的 core calls MUST仍為0，須逐 root 揭露分流

#### Scenario: Runtime證據不能變成持久state
- **WHEN** 完成辨識、序列化、Pause 或以舊 policy/context 的同 fingerprint cache Resume
- **THEN** Bundle／view／guard SHALL不被序列化；stale／無 guard cache MUST被拒絕並隔離 rebuild/replay，原人工及高程不得被清除或降權
