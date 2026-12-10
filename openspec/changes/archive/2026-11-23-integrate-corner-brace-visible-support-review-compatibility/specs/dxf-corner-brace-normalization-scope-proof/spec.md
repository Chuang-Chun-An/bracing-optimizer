## 閱讀導航

- **P0 現在必讀**：R6 全文、visible-finite-support R1/R6/R7、design D1 的啟用 gate。
- **P1 實作前閱讀**：tasks 5–6、既有 main spec R1–R5；producer／authority 不改。
- **P2 需要時再讀**：Change 1 的 metadata 展開證據、style／transform 個案可先跳過；只需確認既有 proof 未被修改。

## MODIFIED Requirements

### Requirement: R6 完整proof亦不得改變正式辨識或持久輸出

Scope metadata 本身 SHALL只描述原有來源與 Workflow 狀態，不得改變既有 geometry、group、人工 record 或工程結果。完整 proof 本身 MUST NOT授權啟用 canonical recognition；未完成 `integrate-corner-brace-visible-support-review-compatibility` 的人工／高程／Resume、diagnostic producer 與核心完整驗收 gates 前，所有正式入口 MUST維持 legacy、canonical calls 為0。

上述整合 gates 通過且正式接線獲准後，只有當次完整同 scope、active、auto-only 且可完整建立 canonical 輸入的 root SHALL可由既有 consumer 使用 canonical core。Protected、pending、excluded、unknown、缺 metadata、矛盾、非唯一 partition 或正常 unsupported input MUST整 root legacy fallback，不做部分啟用；不得以歷史 oracle、67 proved／82 fallback snapshot、同 layer、None 或幾何重合代替實際 proof。Eligibility、metadata producer 與 R1–R5 的 authority 政策 MUST保持。

Fallback SHALL保持原 fragments、geometry、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership、relationships與人工 state。Visible-finite-support R7對fallback僅決定有完整structured證明的unresolved candidate consolidation是否生成正式duplicate warning，不授權canonical physical identity合併、geometry／body變更、刪競爭／ownership／BODY_UNRESOLVED證據或搬root／owner。無足夠structured證明時 SHALL保留原工程證據及原warning並停止producer驗收，不事後按code／root／handles名單刪除。Scope reason 本身 MUST NOT新增 user warning／blocker。Core correctness failure、無法追溯 finite coverage 或非預期程式錯誤 MUST停止 staged 採用，不能轉成成功 fallback。

原 DXF、source geometry／catalogue、Project／Review payload 結構及 schema SHALL保持；scope records／reasons、canonical bundle／view MUST NOT流入持久或 debug serializer，不新增 schema 版本／欄位、persistent cache、UI／public 開關或通用 framework。正式工程派生內容僅能出現已核准的 branch-specific 變化；人工／高程數值、record 及 fingerprint／交易權限 MUST保持。全部 canonical oracle 與真實 mixed-route expected MUST分開驗收，不能宣稱正式結果無條件為513／290或與 legacy 全欄位一致。

#### Scenario: 完整safe proof仍走legacy
- **WHEN** evaluator 已證明完整 same-scope auto-only root，但整合 gates 或正式接線授權尚未完成
- **THEN** 正式辨識 SHALL仍呼叫原 legacy 流程，canonical recognizer 呼叫次數必須為0，geometry 及工程輸出不變

#### Scenario: Fallback不變成新工程問題
- **WHEN** Metadata 缺失或 protected 而產生 fallback reason
- **THEN** 只有私有 scope record 記錄 reason，SHALL保持 legacy geometry 與人工權限，MUST NOT因 proof 失敗新增診斷；候選 consolidation 的非工程 warning 則依 R7 producer 契約處理

#### Scenario: 序列化完全不變
- **WHEN** 執行既有 Project／Review／debug serializer 或 Pause／Resume
- **THEN** Payload schema／欄位結構及原 manual／elevation record 與數值 SHALL保持，不得因 dataclass 遞迴序列化多出 scope records／fallback reasons；合法新派生結果與既有 signature 欄位內容依已核准 branch-specific 契約驗收

#### Scenario: 政策或schema必須改動時停止
- **WHEN** 實作需 schema／通用 framework、取不到既有 Workflow authority、metadata 改寫來源語意、unknown/protected 可能成 safe，或需修改 D1/D2/D3/B1/B2 政策
- **THEN** SHALL停止並提出具體矛盾供 review，不自行擴 scope、遷移、降低人工權限或放寬 proof

#### Scenario: 整合完成後按實際proof分流
- **WHEN** 整合 gates 與正式接線均已獲准，當次 root 具有完整相符 proof、active auto-only authority 及可建立的有限輸入
- **THEN** SHALL僅對該 root 啟用 canonical recognition；其他 root 保持整體 fallback，不能借用此 root 的 proof

#### Scenario: Canonical正確性失敗不偽裝fallback
- **WHEN** 已進 canonical 的 root 出現 union／frame／coverage／selected-ID／terminal／ownership correctness failure 或非預期 exception
- **THEN** MUST停止該 staged 採用並保留原 live Review／Project 及 failure evidence，不得以 legacy 成功掩蓋
