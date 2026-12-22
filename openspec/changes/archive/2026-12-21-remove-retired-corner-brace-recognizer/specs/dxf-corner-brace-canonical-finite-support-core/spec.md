## 閱讀導航

- **必讀**：R8 的 Scenario「Proved與fallback均仍legacy」（內容改為舊算法已自程式移除）；R9 第一段「歷史 canonical references」那一句與 Scenario「三路counterfactual不變更scope」。
- **可先跳過**：兩個 Requirement 的其餘文字與原規格相同，只為符合 MODIFIED 格式而完整複製。

## MODIFIED Requirements

### Requirement: R8 所有正式角撐入口必須共用有限支持核心

所有正式 CornerBrace 入口 SHALL 使用本有限支持核心及相同本體、admission、選擇、Terminal／Ownership、關係重驗規則，包含 Workflow、direct Importer、來源重建、cached／disk Resume、排除／還原與 repair 來源查核。不同來源格式只可轉接真實有限來源及必要證據，MUST NOT 另行執行舊本體、近端板或 legacy axis refinement 產生平行工程答案。保存格式 reader／唯一 mapping 相容性可以保留，不等於保留舊 recognizer。

既有一般 LINE／polyline、INSERT／nested／有效變換、style、完整既有 composite 及原 legacy 支援來源 SHALL 完成支援遷移；不符合模板不等於不符合完整核心。未達來源覆蓋與相容性 gate 前 MUST NOT 宣告舊路徑退役或以部分遷移結案，也不得把原可合法辨識者一律改成 unsupported。真正無效來源依 scope R5 保留具名未解，非預期錯誤 abort，不回舊算法。

正式採用仍 MUST 通過真實 active source、人工決策保護、有效同高程、完整有限關係與所有原工程 gate；幾何成功不得建立跨高程關係、無權 attachment／adoption／forbidden point 或 Project／Solver 效果。Excluded 不產生 active formal。T1–T8 保留合格集合原子重綁、來源獨立性、當地 cuts 與未執行重型調查的如實記錄；正常 miss 沿同一完整核心，適用後當地失敗不換模板／winner，不以省略冒充 proved。

Source geometry／catalogue、binary64 provenance、其他角色及正式 payload 結構／schema SHALL 保持。不得新增 public 新舊版開關、persistent policy／alias／cache 或通用 framework。Private bundle／view／proof／guard 不流入 serializer；derived cache 缺少或不符當前 policy／context 時隔離重建，保留 saved intent。Core correctness、selected IDs／coverage、Terminal／Ownership、foreign evidence 或非預期 exception SHALL 丟棄整個 staged 結果、保護 live state，不 broad-exception retry 舊算法。

#### Scenario: 通過整合才允許正式caller
- **WHEN** 相同來源與有效 inputs 分別從 Workflow、direct Importer 或 Resume 辨識
- **THEN** SHALL 使用同一核心與相同工程規則，不以 caller／保存歷史選擇舊本體或端部算法

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 檢查正式程式碼並執行全入口矩陣
- **THEN** 舊 recognizer（`_corner_brace_candidates_from_group`）、近端板 builder（`build_corner_brace_body_hypotheses`、`_terminal_plates`）與 legacy axis refinement（`_refine_corner_brace_axis_intersections_legacy` 及只供它使用的 helper）SHALL 不存在於正式程式碼，也 MUST NOT 被任何模組匯出；原合法來源、人工重播與錯誤保護仍須通過，不得只改名複製舊算法

#### Scenario: Core異常與legacy隔離
- **WHEN** 遇到來源具名缺項或非預期核心錯誤
- **THEN** SHALL 分別保留具體未解或 abort staged；不得以另一套算法回傳成功或部分發布

#### Scenario: Runtime證據不能變成持久state
- **WHEN** 保存資料可讀但 runtime guard 不符
- **THEN** SHALL 以同一核心隔離重建，保留原人工與高程；不新增 schema，不在 Completed Project Open／Save 自動重辨識

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 處理既有保存資料或舊版本 derived cache，或使用歷史未接線 core reference 作對照
- **THEN** SHALL 保留原人工 record／數值及 fingerprint gate；當前重新辨識一律使用共同核心，reference／舊 reader 不得變成正式舊幾何分支。

### Requirement: R9 核心與既有來源遷移必須逐項驗收

驗收 SHALL 固定當前實際程式／DXF／環境，保存逐 root／constituent／實際有限來源、完整 World／Review／state／completion／確認及所有正式入口 baseline。歷史 canonical references SHALL 保留作只讀對照；舊 recognizer 已自程式移除，歷史 legacy 對照只保留在已封存的驗收證據中，不再以可執行程式保存。上述對照均不作產品 fallback、固定 root 數或強制工程結果的證明；禁止為湊歷史數字偽造 scope。

原 canonical 已支援來源 SHALL 逐 selected supports、width／midline、admission、finite Terminal／Ownership、工程選項／candidate points／catalogue、formal／relationships、diagnostics 及人工設定核對。原 legacy 來源 SHALL 全部有統一核心的逐項遷移結果與原來源證明，包含目前可取得的六組 composite 索引；不能只比正式支數、刪私有／debug 整段、排序全部輸出或放寬 assertion／golden。

Mixed-style 驗收 SHALL 包含 exact 重複／反向／部分重疊／相接、嚴格近似正反例、獨立 offset／短支持／正 gap、重排及未知／矛盾 style／visibility／foreign evidence。當前 Y05 第一層 SHALL 對 A 組 65 支逐身分核對原來源、Body／selected supports、工程線、admission、Terminal／Ownership、正式關係、選項／catalogue、完整 World／Review／診斷與設定；其他非正式來源也 SHALL 列完整遷移結果，不能只保留已知成功組。CB1／F9E 的 20 實線型＋4 patterned SHALL 全部保留並回查原 leaf／bits／coverage，不只餵原 6 條 selected 線，也不按 handle／線型白名單給資格。純幾何控制或支數恢復不構成正式遷移 gate 通過；工程差異仍依下文逐項驗收。

Body／Terminal 等舊派生解釋可在同一已成立的有限支持規則下改正，但 MUST 先提供逐項來源、原因與預期差異；合法構件、人工決策、真正競爭／歧義、跨組反證及 blocker 不得無理由消失。新的工程政策、無法安全支援既有來源、超出已核准模板總界限或需要 schema migration SHALL 停止相應 gate 回 review，不能自動擴門檻、停用模板、保留 runtime 暗門或改寫 corpus 補通過。

歷史 seeds／windows／pairs、selected-only frame、exact／direct representative、1 ULP／正 gap、finite cuts／continuation／完整 Ownership oracle SHALL 保持；低階幾何成功不授予 live source／manual 權限。模板仍依 T7 核對完整／省略差異，不能偽造未列舉 evidence。Y05 wall-time SHALL 另列正常完整成本與觀察計時；本案不以局部較快宣稱解決雙圍令效能問題。

#### Scenario: 既有來源不能靠unsupported退役
- **WHEN** 舊入口合法來源在統一核心中缺轉接或必要證據
- **THEN** SHALL 停止來源覆蓋 gate 並補齊該既有能力，不能全改 unsupported 或保留舊 runtime 分支結案

#### Scenario: 工程差異先對帳
- **WHEN** 原 legacy Terminal 或 Body evidence 與統一有限支持結果不同
- **THEN** SHALL 逐實際支持、有限接觸及後段工程結果說明差異，確認人工保護及合法構件未退化；未證明差異不得直接採用

#### Scenario: CB1與Y05第一層不能靠丟線恢復支數
- **WHEN** 遷移當前 CB1 的 mixed-style 來源與 Y05 第一層完整來源集合
- **THEN** SHALL 以全部原來源經統一核心逐筆對帳原 65 支及完整工程結果，保留未選與未正式來源；不得刪 patterned、只取舊 selected、偽造共同 style／authority 或由舊算法補回

#### Scenario: 反例與不安全修改
- **WHEN** 1 ULP、正 gap、來源／settings／高程／authority 改變、foreign token 或 abort 發生
- **THEN** SHALL 保持原硬邊界、freshness 與原子性，保留完整 failure evidence，不用舊流程掩蓋

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 使用歷史 10,071-pair／514 raw-body 索引或當前固定 ledger 驗核心
- **THEN** SHALL 逐 physical supports、共同 frame、width、接受／拒絕理由及完整來源核對，不用總數、歷史 safe 分類或強制 root 名單取代當次 proof。

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史 oracle 涵蓋的來源目前缺 raw／leaf／owner／authority 證據
- **THEN** SHALL 分開幾何控制與 live 採用資格，保留原資料及具名缺項；不得偽造 scope，也不得靠舊 runtime 算法結案。

#### Scenario: 需超出既定政策
- **WHEN** 實作超出本案來源轉接／分流退役／採用分工而要改數值、一般分組政策、Ownership resolver、人工權限或 schema
- **THEN** SHALL 列具體矛盾停止 review，不放寬 ε、刪候選或用 cache 補驗收。

#### Scenario: 三路counterfactual不變更scope
- **WHEN** 以已封存的 legacy 證據、exact／tolerant 的歷史控制或隔離試算對照統一核心
- **THEN** SHALL 保存完整 supports／tracks／pairs／Body／Terminal／Ownership／formal／relationships／diagnostics／catalogue／provenance；控制不得授予 live authority 或保留產品舊入口。

#### Scenario: 近似正規化後完整新集合
- **WHEN** 合法近似去重改變合法 windows、Body 或 automatic Terminal／Ownership evidence
- **THEN** SHALL 按新支持完整重算，保留所有合法 hypotheses 及反證，不補舊子集合、不改 gates；人工資料仍依唯一當次 mapping 保護。

#### Scenario: 省略重型分析仍保留全部工程線選項
- **WHEN** 同一當地本體依 T8 省略重型 Ownership
- **THEN** SHALL 保持 finite pieces／cuts／carrier witness、boundary、工程選項／candidate points／catalogue，僅列明未執行調查與 guard 差異；不得刪 cuts 或將此差異擴成跨生命周期幾何預算。
