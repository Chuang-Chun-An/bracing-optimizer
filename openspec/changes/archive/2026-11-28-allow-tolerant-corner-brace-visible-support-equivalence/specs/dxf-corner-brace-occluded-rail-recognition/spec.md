# dxf-corner-brace-occluded-rail-recognition Delta

## 閱讀導航

- **P0 現在必讀**：本頁修改的 scope／有限支持規則及新增 scenarios；驗收後正式定稿精確`1e-10 mm`，任何正 gap 仍禁止。現況見[最終驗證](../../verification-report.md)；後文候選與Gate敘述保留規劃條件及歷史。
- **P1 實作前閱讀**：[design.md](../../design.md) D1–D6 與 [tasks.md](../../tasks.md) Stages A–E；本頁全部 Requirements 及原主規格未修改的相關 consumer 契約。
- **P2 需要時再讀**：[planning-evidence.md](../../planning-evidence.md)；未涉及的 Solver／UI 規格與 archived 量測可先跳過。

## MODIFIED Requirements

### Requirement: 完整候選必須全部列舉並優先於遮蔽 fallback

系統 MUST 先依 dxf-corner-brace-visible-finite-support R1–R5，在可證明相同工程 scope 內由 maximal continuous physical finite supports（exact union或visible-finite-support R2嚴格證明之既有近似重畫代表） 建立無方向性的 canonical direction，並由該方向產生 deterministic canonical normal；不能證明同 scope 者保持原 fragments 與原方向 seed 規則。每個方向差 `<=2°` 的 fragment SHALL 具有 normal offset；同一 RailTrack hypothesis MUST 滿足 `max(normal_offsets)-min(normal_offsets) <=25.0 mm`。合法 scope 內至少一條長度 `>=100.0 mm` 的 maximal continuous physical support（同上R2） 才可建立方向；較短 supports 只能加入已成立的方向 hypothesis。Graph intersection 分割後的小 edges MUST NOT 重新套用此 seed 門檻；任何正 gap MUST NOT 拼成 continuous support。

系統 MUST 全列舉所有非等價 RailTrack hypotheses，不得使用 first seed、first-fit、entity order、fragment iteration order、line start／end 或第一條 supporting line 作為隱性 winner。Track offset MUST使用 R3 所定義唯一 physical finite support 的弧長加權，不以 raw fragments 或 canonical intervals 數量加權；body width／midline MUST由selected supports決定的同一body common frame計算。每個 root track 將 finite coverage 投影至自己的 normalized supporting line，合併 overlap 與 `<=50.0 mm` seams；union length MUST NOT 重複計算。Body測量投影 MUST NOT回寫root track或改變既有selection評分；relationship station／coverage／gap MUST使用一致body frame。此 downstream seam policy MUST NOT 延長 canonical visible geometry 或計入實際來源長度／板外 continuation。Track pair 亦 MUST 全列舉，不得先套用固定 `80%` finite projection overlap、longest-first 或端板必要條件。

系統 MUST 建立 relationship-independent `BodyGeometryEvidence`，且只保存 exact source identity、fragments、RailTracks、selected pair、normalized supporting lines、canonical direction／normal、midline、separation、merged source intervals 與 terminal-plate evidence。Expected span、slenderness、coverage、gaps、occluders、extension、complete／occluded classification 及 hard-valid outcome MUST NOT 保存於 body evidence。

在完整列舉之後、body set 選擇之前，系統 SHALL 依 `dxf-corner-brace-end-plate-ownership`，以原始來源圖 → 全部 body／terminal 的錨定完整外框 → 附屬關係 → 互相影響 component 的完整唯一分解 → 篩除已證明附屬 eligibility 的順序處理。未通過錨定的一般閉合輪廓 MUST NOT 進入端板候選或端板歧義計數；每筆排除 MUST 證明實際閉合 polygon 的全段包含、B 的全部本體支持與相關競爭反證，而非只測 selected pair 或 bounding box。

此為有結構化來源證據的附屬分類，不是以端板存在與否決定所有 body 的資格。系統 MUST 保留全部原始線段、原端板線／遮蔽證據、宿主幾何與 signature，以及沒有歸屬證明的競爭假設；不得先以最大候選數量、最長本體、Waler／Strut 連接成功或輸入順序決定宿主，再倒推端板歸屬。僅衍生假設的獨立資格可在選擇、assessment 及診斷之前被篩除；不得事後按 code／handle／source 清除錯誤。未決 component 保留原有 ambiguity／unresolved；無交互依賴的已證明 component 可獨立採用，真正多本體及同 source 其他問題繼續依原流程處理。

每個通過附屬分類及本體集合選擇、保留供工程判定的 body，對每組 active finite Waler／Strut identities MUST 建立獨立 `BodyRelationshipAssessment`。Complete／occluded classification 只可在 assessment 完成逐軌 coverage、extension 與 gap validation 後產生。端板可作 terminal evidence 或在唯一實際連接某 pair 時協助消歧，但零、一或兩端板均不得單獨改變 eligibility。

#### Scenario: 零端板、單端板與雙端板使用相同 body 類型
- **WHEN** 同等 selected RailTracks 分別具有零、一或兩片 terminal plates
- **THEN** 系統 SHALL 以同一 `BodyGeometryEvidence` 契約表示本體
- **AND** MUST NOT 只因端板數量決定 complete／occluded 或 hard-valid

#### Scenario: 50 mm seam 合併
- **WHEN** 同一 track 上相鄰 intervals 的 gap 恰好為 `50.0 mm`
- **THEN** 系統 SHALL 合併該 seam
- **AND** SHALL NOT 要求 occluder evidence

#### Scenario: 100 mm direction seed 邊界
- **WHEN** 合法 scope 的 maximal continuous physical support（同上R2） 長度恰好為 `100.0 mm`
- **THEN** 該 support SHALL 可建立 direction hypothesis，即使原 fragments 或 graph edges 都小於100mm
- **AND** 較短的獨立 support MUST NOT 單獨建立方向，正 gap 不得拼成 seed；scope 未證明者仍保留原 fragment 規則

#### Scenario: Normal offsets 0、20、40 mm
- **WHEN** 同方向 fragments 的 normal offsets 為 `0`、`20`、`40 mm`
- **THEN** 系統 SHALL 保留 `{0,20}` 與 `{20,40}` 等所有合法非等價 hypotheses
- **AND** MUST NOT 將 spread `40 mm` 的 `{0,20,40}` 合併為同一 track

#### Scenario: Fragment permutation 不影響結果
- **WHEN** 相同 fragments 以任意 entity／iteration order 輸入
- **THEN** 系統 SHALL 產生相同 normalized RailTrack hypotheses、body outcomes 與 diagnostics

#### Scenario: Line start end 反轉不影響結果
- **WHEN** 任一 fragment 的 start／end 被反轉
- **THEN** canonical direction、normal、track identity、body 與 diagnostics SHALL 維持幾何等價

#### Scenario: 無法唯一分配 fragment
- **WHEN** shared fragment 支持多個非等價 track／body hypotheses，且後續 evidence 無法唯一消歧
- **THEN** 系統 MUST 保留 competing hypotheses 並回報 body ambiguity
- **AND** MUST NOT 使用 first-fit 或輸入順序選擇

#### Scenario: S7 類低投影重疊仍須評估
- **WHEN** 合法 track pair 的原始有限單段 projection overlap 低於舊 `80%`，但 body 與某 relationship 的正式 hard gates 全部合格
- **THEN** 系統 MUST NOT 因舊 projection gate 提前淘汰

#### Scenario: 完整列舉後存在可建立集合
- **WHEN** 全部 track-pair hypotheses 完成列舉、等價合併與 conflict evaluation，且存在唯一合法 body set
- **THEN** 系統 SHALL 使用該 set 繼續建立 relationship assessments

#### Scenario: 完整斜切或梯形 CornerBrace body
- **WHEN** 兩條 selected RailTracks 形成合法斜切或梯形 body geometry
- **THEN** 系統 SHALL 保存相同 `BodyGeometryEvidence` 欄位
- **AND** complete／occluded classification SHALL 留待各 relationship assessment 決定

#### Scenario: 任意封閉梯形不足以成立
- **WHEN** 封閉形狀無法唯一提供合格 RailTracks、separation與midline
- **THEN** 系統 MUST NOT 只因封閉拓撲建立 body

#### Scenario: 多個完整候選安全可分割
- **WHEN** 多個 body hypotheses 不共用 fragments／tracks 且具有唯一可分割集合
- **THEN** 系統 MAY 建立多份獨立 body evidence

#### Scenario: 完整候選競爭相同 evidence
- **WHEN** 多個非等價 bodies 競爭相同 fragments或tracks且無法消歧
- **THEN** 系統 MUST 回報 body ambiguity

#### Scenario: 只有窄線完整候選
- **WHEN** 所有候選 separation 都不大於 `250 mm`
- **THEN** 系統 MUST 保持 body零解，不得進入relationship assessment

#### Scenario: 完整端板只排除有唯一歸屬的附屬假候選
- **WHEN** A 與端板細線 B、C 全部完成列舉，特定 A／terminal／P 通過原始有限支持錨定，B、C 的全部本體支持位於 P 實際多邊形且無獨立反證，相關 component 分解唯一無循環
- **THEN** 系統 SHALL 保留原始來源與完整證據鏈，僅排除 B、C 的獨立本體資格，再對其餘本體執行既有集合選擇、relationship assessments 及診斷
- **AND** SHALL 保持 A signature／rails／width／midline 不變，保留 A 及同來源其他假設的正常 blocker；獨立 component 的歧義不否定本次證明
- **AND** MUST NOT 將這項排除擴及缺外框、歸屬不明或有獨立本體證據的候選

#### Scenario: 完整外框不足時仍保留原列舉結果
- **WHEN** 端板只有殘線、缺邊、未錨定輪廓、無真正原始板外 continuation，或相關 component 不能證明唯一宿主／完整附屬分解
- **THEN** 系統 SHALL 保留該 component 原有假設及既有 ambiguity／unresolved 處理，不補邊、不以 25／50 mm 拼合、不用關聯結果反推
- **AND** 沒有端板的 body SHALL 仍可依既有條件成立

#### Scenario: Canonical支持不得依raw票數改變本體
- **WHEN** 同scope相同visible support只改duplicate、covered或exact adjacent fragmentation
- **THEN** seed、width、midline及工程body結果 SHALL依 R1–R5保持表示不變性；原fragment IDs及全部來源 SHALL保留provenance
- **AND** terminal cut SHALL來自可見finite contacts，不將hidden endpoints作額外物理邊界；端板唯一歸屬及全部工程gates SHALL不變

#### Scenario: 嚴格近似重畫不增加支持票數
- **WHEN** 同scope來源通過visible-finite-support R2完整direct representative且root operation proof完整
- **THEN** SHALL只提供一次direction／RailTrack／pair／width／raw body及terminal／ownership計算支持，原identity／coverage全保留；舊automatic候選可依R9消失或重組，新physical supports須完整重算所有windows／pairs／body／terminal／ownership及diagnostics，不要求舊automatic counterpart，原raw及人工引用完整保護，不擴大2°／25mm／50mm或其他工程gates、不近似body／terminal／ownership或刪真反證

#### Scenario: 正規化不補舊較窄window
- **WHEN** 合格近似去重使舊automatic較窄window不再是新支持集合的合法maximal window
- **THEN** MUST NOT為舊候選額外列舉子集合或修改25mm／width／midline；SHALL完整列舉新合法windows及其全部衍生證據，人工引用另依visible R9保護
