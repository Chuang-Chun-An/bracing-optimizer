# 圍令正式化後構件連接診斷 delta

## 閱讀導航

- **P0 現在必讀**：「正式化後必須原子重建下游結果」新增的三 scope／三 outcome 規則，以及「Affected 但未完成重驗不得清舊診斷」「完整重驗但目前仍非法會更新理由」「Diagnostic provenance 不唯一時不猜測刪除」scenarios。
- **P1 實作前閱讀**：[proposal](../../proposal.md)「主要流程」「In Scope／Out of Scope」；[design](../../design.md) D1～D4；本 requirement 其餘新增 scenarios 與原有原子提交／重播 scenarios。
- **P2 需要時再讀**：[主規格](../../../../specs/dxf-waler-engineering-line-repair/spec.md)「只解除被人工裁決取代的問題」「人工裁決必須可安全保存與重驗」；本次未修改的人工操作資格、寬度與材料、Y29 其餘阻擋案例可先跳過。

以下完整保留既有 requirement 與原 scenarios，新增明確的正式連接失敗處理及驗收邊界；不新增 capability 或修改自動辨識門檻。

## MODIFIED Requirements

### Requirement: 正式化後必須原子重建下游結果

人工正式化 SHALL 是單一 staged Review mutation。系統 MUST先以選定WCS line建立staged result，丟棄或取代以provisional axis建立的舊terminal evidence／relations，再以人工線作為contact face重建Strut／Brace structured terminal topology、connections、candidate points、component associations、double-support eligibility、Waler contact review baseline、formal Brace adjustment baseline、validation diagnostics、Review items與`can_import`。只重算`from_waler`／`to_waler`或只刪除舊diagnostic，不構成完整重建。所有downstream consumer MUST使用同一條人工正式線，不得各自重新選擇envelope、outer face或provisional axis。

Validation diagnostics SHALL由重建後的current terminal／connection／association facts產生；正式化前以provisional axis、未選envelope interpretation或未完成automatic contact finalization建立的舊diagnostic集合不得直接併入提交後結果。候選點與CAD人工線、interactive formalization、合法manual replay、same-fingerprint Resume及exact source restore只要提交相同人工decision，MUST使用相同downstream rebuild與diagnostic contract。

合法人工decision對其exact Waler的contact line具有最高authority。Fresh automatic recognition MAY先建立目前source／member baseline，但只要manual decision的fingerprint／lifecycle、exact subject與人工線重驗成功，系統 MUST最後套用manual line並維持`manual_repair`；automatic outcome MUST NOT為同一Waler重新選面、因automatic winner不同而否決人工線、或覆寫人工幾何。Changed-content compatible recovery、exact subject不存在或人工線validation失敗仍 SHALL依既有needs-review／disabled contract處理，不構成automatic authority高於manual authority。

支撐側 SHALL 由重建後的 current terminal evidence依既有 unique-first precedence判斷，並由 authoritative member body位於人工接觸線哪一側導出 `support_normal_world`；人工線本身就是接觸面，支撐側只決定法向，不再選擇另一條外側面。若 authoritative evidence分布在兩側或完全沒有可靠 evidence，`support_normal_world` SHALL 為 unknown。unknown MUST NOT 使人工正式化失效，但後續背填／寬度調整 MUST 依既有 `WALER_SUPPORT_SIDE_UNKNOWN` 原子阻擋，不得猜測方向。

連到該 Waler且已建立完整正式連接的 Brace SHALL 以人工接觸線重建 immutable adjustment baseline。後續調整該 Waler時，Brace SHALL 沿用既有 rigid-translation規則；若支撐側 unknown或 rigid translation無合法解，整次 adjustment MUST 失敗且 Waler、Brace、review baseline與manual override狀態不變。

系統 MUST區分mutation integrity failure與合法current Review blocker。Target／人工線不合法、revision或fingerprint stale、structured rebuild例外或不完整、staged projection無法完成等integrity failure MUST拒絕整筆mutation並保留提交前state。相反地，若重建本身完整，但current facts仍產生terminal identity ambiguity、overlap competition、未連接、association failure或其他合法blocker，系統 SHALL提交已驗證的manual formal line及完整current result，並以該blocker維持`can_import == false`；不得因blocker存在回復舊provisional geometry。

只有全部integrity validation成功時，系統才 SHALL原子採用新的WCS result、projected result、人工decision與confirmation invalidation。使用者取消或stale-plan validation失敗時 MUST丟棄staged state。正式Project input、Solver result、Solver memory與候選cache MUST保持不變，直到使用者依既有Review completion流程完成匯入。


本次新增的 diagnostic replacement SHALL 明確區分三個邏輯 scope 或功能等價的 runtime scopes，MUST NOT 以 affected membership 直接授權刪除舊診斷：

- **AffectedMemberSet**：既有 repair contract 的 old connection／terminal topology、current terminal evidence／competition 或其他已成立的相關 evidence，顯示本次 target Waler formalization 可能改變其 connection truth、因此需要重驗的 Strut／Brace。此集合 SHALL 只決定誰需重新評估，MUST NOT 決定哪些 old diagnostics 可刪除。
- **ReevaluatedMemberSet**：AffectedMemberSet 中本次 staged rebuild 已完成全部適用 current engineering assessment，且具有完整 connection outcome 與 diagnostic outcome 的 member。Current valid 與 complete current-invalid／ambiguous／blocked SHALL 都可進入此集合；MUST NOT 將 reevaluated 等同 valid。
- **ReplaceableDiagnosticSet**：只有 owner 在 ReevaluatedMemberSet、可由 role＋normalized complete member/source identity 唯一歸屬、producer／family 可確認屬本次 formal connection assessment、且該 old diagnostic 的 engineering truth 已由本次 assessment 完整取代的本案舊診斷，才 SHALL 進入此集合。只有此集合的 old diagnostics 可因本次新增 replacement 而移除或由 current diagnostics 取代。

完整 Strut assessment SHALL 沿既有正式 contract 涵蓋全部適用的完整來源身分、current canonical formal contact geometry、structured terminal topology、finite intersection、高程、長度／幾何、唯一性／competition、from/to relation 及 current connection／diagnostic outcome；Brace SHALL 使用完整 current `BraceTerminalVerdict` 或功能等價的既有正式 verdict，包含 resolved 及 failure reasons。僅有兩端 ID、target formal、部分 topology、partial evidence 或 candidate intersection MUST NOT 構成 complete reevaluation。明確完成「未連接／另一端 provisional／歧義」判定 SHALL 是 complete-invalid；未取得必要 assessment／required outcome 才是 incomplete。此完整性要求 MUST NOT 新增或改變任何既有 engineering gate。

Replacement identity SHALL 至少組合 member role、normalized complete member/source identity、可確認的 diagnostic producer／family 與本次完整 reevaluation scope；若 existing diagnostic model 已有可驗證完整來源身分的 stable member/source reference，SHALL 優先使用該既有 reference。Code SHALL 只作 classification，MUST NOT 作 ownership identity 或取代權限的主索引。系統 MUST NOT 使用 code alone、message text、display member ID、nearest geometry、任一 source_handle intersection 或 list position 授權取代。Producer／family 判定 SHALL 使用既有 producer semantics 與來源 context；無法確認時 MUST 保留舊訊息，不新增 diagnostic persistence 或 provenance schema。

本案新增的 replacement 範圍 SHALL 僅限 Strut／Brace 的 stale `WALER_CONTACT_FINALIZE_FAILED` 及 Strut 的 stale `BIM_BLOCK_WALER_FINALIZE_FAILED`。Waler/global context 同碼、無關構件、未知碼、第三種未證實 stale code MUST NOT 擴入此 scope；發現第三種 code 時 SHALL 先回報、補 evidence 並修訂 planning。Waler 四碼 legacy disposition 及其他既有 producers SHALL 沿原 contract，不因本案擴大。

系統 SHALL 先完成 AffectedMemberSet 各 member 的 current assessment，再由完整評估及唯一 ownership 建立 ReplaceableDiagnosticSet，使用同一 current-diagnostic replacement projection 產生 staged messages，MUST NOT 先全域刪 code 再嘗試補問題。每個 ReevaluatedMember 的 complete CurrentEvaluation SHALL 是本次 connection-diagnostic truth；ReplaceableDiagnosticSet 的 old messages MUST NOT 直接 carry forward，不在該集合且未由其他既有 contract 重建的 old messages SHALL 原樣保留 severity、code、message、role、source handles 與 member references，不正規化或重新分類。

- **Current valid**：全部適用既有 connection gates 成立時，可取代的 stale failure SHALL 消失，對應 current failure set SHALL 為空，MUST NOT 產生該已解決 connection 問題的替代 blocker；無其他 blocker 才可 `can_import == true`。
- **Current complete-invalid／blocked**：完整評估已完成，但仍有 missing connection、other-end provisional、terminal identity ambiguity、overlap／competition、高程不合、invalid finite geometry／length、Brace current failure 或其他既有 blocker 時，member SHALL 仍屬 ReevaluatedMemberSet；可取代的 stale reason SHALL 由 current reason 取代，MUST NOT 因 current invalid 而保留過期理由；目前 blocker SHALL 維持 `can_import == false`，合法 manual formal line SHALL 可一起提交。
- **Reevaluation incomplete**：任何 affected member 的 assessment 發生 exception、missing mandatory fact、partial／internally inconsistent result、缺少必要完整 verdict、current identity collision 導致無安全 outcome，或無法建立 required current outcome 時，SHALL 屬 mutation integrity failure。系統 MUST 拒絕整筆 staged mutation，保留全部 committed Waler、connections、structured topology、diagnostics、ProblemRecords、ReviewItems、人工決策、confirmations 與 candidate state；MUST NOT 清除該構件舊診斷並提交其他構件新狀態，亦 MUST NOT 建立新的 partial-commit policy。

Engineering reevaluation 完整但 old diagnostic provenance／family 無法唯一確認時，member SHALL 仍可屬 ReevaluatedMemberSet，該 old diagnostic MUST NOT 進入 ReplaceableDiagnosticSet，且 SHALL 保留全部原欄位與既有 severity／Review semantics；其他唯一可取代診斷 SHALL 正常投影。此情況 MUST NOT 與 current engineering rebuild incomplete 混同，不得僅因 old provenance 不明而猜測刪除或建立新的工程 failure；是否阻擋完成匯入 SHALL 依保留訊息既有語意判定。相反地，工程必需的 current identity／assessment 不完整 SHALL 整筆 rollback，不能用保留舊訊息代替必要重驗。

本次補強屬於 DXF Review Engineering Hard Constraint 的結果一致性要求；錯誤代碼與問題投影是其可驗證介面，不改變任何 Solver Preference、Heuristic 或既有幾何數值邊界。

#### Scenario: 相關構件依人工正式線重建

- **WHEN** 一支 provisional Waler 成功採用人工正式線
- **THEN** 所有相關 Strut／Brace connection 與衍生資料 SHALL 由該線重新建立
- **AND** 舊 provisional intersection、舊 contact face 或舊 association MUST NOT 繼續作為正式結果

#### Scenario: Structured terminal topology不得沿用舊provisional facts

- **WHEN** 人工正式線與正式化前的provisional axis在位置或交會關係上不同
- **THEN** 受影響Strut／Brace的structured terminal topology、terminal verdict與幾何connection SHALL全部依人工線重新建立
- **AND** 系統 MUST NOT只更新`from_waler`／`to_waler`而保留正式化前的structured topology

#### Scenario: 診斷與 Review projection 使用重建結果

- **WHEN** staged formalization已依人工正式線完成terminal、connection與association rebuild
- **THEN** validation diagnostics、ProblemRecords、ReviewItems與`can_import` SHALL全部由同一staged result產生
- **AND** 提交後畫面 MUST NOT同時顯示formal Waler與只對舊provisional contact outcome成立的blocking diagnostic

#### Scenario: 候選點與 CAD 正式化使用相同重建契約

- **WHEN** 兩次等價人工正式化分別以`manual_candidate_points`與`cad_manual`提供相同合法WCS line
- **THEN** 兩者 SHALL產生幾何與diagnostic語意等價的terminal、connection、ReviewItems及`can_import`
- **AND** 任一路徑 MUST NOT沿用正式化前的複合contact-face blocker

#### Scenario: 構件同側時取得支撐側

- **WHEN** 人工正式化後重建的 authoritative Strut／Brace terminal evidence均使構件本體位於人工接觸線同一側
- **THEN** 系統 SHALL 依既有 unique-first precedence建立指向該側的 `support_normal_world`
- **AND** 人工線 SHALL 繼續作為 contact face，不得再選擇 envelope outer face

#### Scenario: 兩側衝突時支撐側 unknown但正式化成立

- **WHEN** 人工正式化後的 authoritative terminal evidence使構件本體分布於人工接觸線兩側
- **THEN** Waler SHALL 維持已成立的人工 formal contact face，且 `support_normal_world` SHALL 為 unknown
- **AND** 後續背填／寬度 adjustment SHALL 以 `WALER_SUPPORT_SIDE_UNKNOWN` 阻擋並保持全部狀態不變

#### Scenario: 無構件證據時支撐側 unknown但正式化成立

- **WHEN** 人工正式化後沒有任何可靠 Strut／Brace terminal evidence可判斷支撐側
- **THEN** Waler SHALL 維持已成立的人工 formal contact face，且 `support_normal_world` SHALL 為 unknown
- **AND** 後續背填／寬度 adjustment SHALL 以 `WALER_SUPPORT_SIDE_UNKNOWN` 阻擋，不得由線方向、drawing centroid或 envelope猜測支撐側

#### Scenario: 人工正式化後調整背填並剛體平移 Brace

- **WHEN** 人工正式化後已依新 contact line重建 formal Brace adjustment baseline，且使用者合法調整該 Waler背填
- **THEN** 連到該 Waler的 Brace SHALL 依既有 rigid-translation規則從新 baseline計算兩端共同位移
- **AND** Brace角度與長度 SHALL 在既有 tolerance內保持不變

#### Scenario: 重建產生新的連接問題

- **WHEN** 人工正式線本身合法，但重建後某 Strut／Brace 無法建立合法連接
- **THEN** Waler SHALL 維持已提交的人工 formal line
- **AND** 新的 member connection problem SHALL 依既有 severity 阻止或警告 Review，不得回復成舊 provisional geometry

#### Scenario: 合法Review blocker可隨人工正式線提交

- **WHEN** 人工線、exact subject及完整structured rebuild皆通過integrity validation，但目前facts仍有terminal ambiguity、overlap competition或未連接問題
- **THEN** 系統 SHALL提交Waler的manual formal line與同一staged result
- **AND** 對應current blocker SHALL維持`can_import == false`，不得把整次mutation當作失敗或回復provisional line

#### Scenario: Manual replay 亦不得恢復舊診斷

- **WHEN** same-fingerprint Resume或exact source restore合法重播既有人工正式化decision
- **THEN** downstream diagnostics與Review projection SHALL由目前canonical facts重建
- **AND** 保存狀態中只對舊provisional contact outcome成立的diagnostic MUST NOT恢復為current blocker

#### Scenario: Fresh automatic recognition後人工結果仍具最高權限

- **WHEN** same-fingerprint replay或exact source restore先得到一個`formal/automatic` Waler，且保存的人工正式化decision仍對同一exact subject有效
- **THEN** replay完成後Waler SHALL使用保存的人工線並標示`formal/manual_repair`
- **AND** automatic contact face MUST NOT重新選面、否決或覆寫該人工結果

#### Scenario: Automatic outcome不得以support side unknown撤銷人工線

- **WHEN** 人工正式線已通過validation，但重建後沒有可靠單側evidence或evidence分布兩側
- **THEN** 人工contact face SHALL維持formal且`support_normal_world` SHALL為unknown
- **AND** 系統 MUST NOT恢復automatic outer face或provisional axis；後續adjustment依既有blocker處理

#### Scenario: 提交過程失敗

- **WHEN** staged rebuild拋出例外、回傳不完整或不一致的structured result，或提交前subject／revision／fingerprint重驗失敗
- **THEN** 系統 MUST 保留提交前完整 live Review state
- **AND** MUST NOT 留下 formal Waler 配舊 diagnostics、或 provisional Waler 配新 connections 的混合狀態

#### Scenario: 支撐連接恢復後舊正式連接錯誤消失

- **WHEN** 實際 DXF 辨識建立三支水平圍令及分別位於中間圍令兩側的兩支 Strut，中間圍令因側向證據衝突為 provisional，且兩支 Strut 各有 `WALER_CONTACT_FINALIZE_FAILED`
- **AND** 兩筆 failure 真正由既有 current producer 產生，且可各自以 role＋normalized complete source identity 唯一歸屬於相應 Strut，而非手動注入錯誤文字
- **AND** 使用者正式採用中間圍令的合法接觸線，使兩支 Strut 的兩端各自唯一連接不同正式圍令，且沒有其他 blocking problems
- **THEN** 兩支 Strut 的完整 current assessment SHALL 進入 ReevaluatedMemberSet，兩筆符合 ownership／producer／取代 truth 條件的 old failure SHALL 進入 ReplaceableDiagnosticSet，並由 current valid outcome 的空 failure set 取代；geometry、structured topology 與連接 SHALL 反映同次人工線
- **AND** validation messages、ProblemRecords、ReviewItems SHALL 不再含該舊失敗，`can_import` SHALL 為 true
- **AND** 即使兩側證據使 `support_normal_world` 為 unknown，人工線 SHALL 維持 formal，後續 adjustment 仍依原限制處理

#### Scenario: BIM 支撐正式連接恢復後取代舊失敗

- **WHEN** 具有已選 Waler 來源證據的 Strut 因先前圍令未完成正式接觸面而產生 `BIM_BLOCK_WALER_FINALIZE_FAILED`
- **AND** 合法人工正式化後，該構件已依現行工程規則完整重驗並可完成正式連接
- **AND** 該 old diagnostic 可唯一歸屬於本次 ReevaluatedMember，producer／family 符合本案 scope，且 old truth 已被 complete assessment 取代
- **THEN** 該舊錯誤 SHALL 不再出現在提交後的構件問題與完成資格判定
- **AND** 系統 MUST NOT 為消除錯誤放寬來源身分、高程、有限交點或其他既有合法性條件

#### Scenario: 斜撐正式連接恢復後取代舊失敗

- **WHEN** 受影響 Brace 曾有 `WALER_CONTACT_FINALIZE_FAILED`，且人工正式化後兩端的目前正式連接判定完整成立
- **AND** 該 old failure 的 role、完整來源 owner、producer／family 與本次 complete assessment scope 唯一一致，且 old truth 已被完整取代
- **THEN** 舊 finalization failure SHALL 消失，Brace 的正式幾何與連接 SHALL 與同次重建結果一致
- **AND** 若沒有其他 blocking problems，該舊錯誤 MUST NOT 阻止完成匯入

#### Scenario: 目前仍有連接問題時繼續阻擋

- **WHEN** 正式化後受影響構件仍有端點未連接、另一端圍令仍 provisional、terminal identity ambiguity、不同高程或有限幾何／長度不合法之一
- **AND** 該 member 的 current engineering assessment 已完整完成
- **THEN** 該 member SHALL 屬 ReevaluatedMemberSet，系統 SHALL 以目前原因取代可取代的舊失敗，產生既有類型的 blocking diagnostic 並維持 `can_import == false`
- **AND** 僅有兩端 Waler ID MUST NOT 被當作正式連接成功證明；系統 MUST NOT 保留過期理由來代替新原因，亦 MUST NOT 為了清錯誤選定 competing winner
- **AND** 若重建完整且人工線本身合法，Waler 的 manual formal line SHALL 依既有契約提交

#### Scenario: 無關或無法唯一歸屬的失敗不得被清除

- **WHEN** 本次正式化同時遇到其他構件的同代碼訊息、Waler-role 的 finalization failure、未知診斷，或不能唯一歸屬於已重驗構件的來源訊息
- **THEN** 這些問題 MUST NOT 因代碼、顯示 ID、文字或任意 source-handle 交集被刪除
- **AND** 未納入 ReplaceableDiagnosticSet 的既有訊息 SHALL 保留原 severity、code、role、message、source handles 與 member IDs；old diagnostic 歸屬不明本身不代表工程重驗不完整，兩者 SHALL 分別依各自 contract 處理

#### Scenario: 點位與 CAD 及再次採用具有相同診斷結果

- **WHEN** 使用者以點位清單、CAD 線或對已人工正式化圍令再次採用，提交相同合法人工線且目前來源與工程事實相同
- **THEN** 受影響構件的正式連接及 finalization diagnostics SHALL 語意等價
- **AND** 工具外一般選點或只讀刷新 MUST NOT 被當作本次正式化操作

#### Scenario: 續作及同來源還原不得帶回舊正式連接失敗

- **WHEN** 同一有效人工正式化決策經合法 replay、same-fingerprint Resume 或 exact source restore 重播，並依目前來源執行 current assessment
- **THEN** 若 current assessment 完整且 valid，該構件已解決且符合 ReplaceableDiagnosticSet 的舊 finalization failure SHALL 不再進入 validation messages、ProblemRecords、ReviewItems 或完成資格
- **AND** 重播遇到 complete current-invalid SHALL 沿相同 current reason replacement 契約提交人工線與 blocker；complete assessment＋ambiguous old provenance SHALL 保留該訊息；current assessment incomplete SHALL 整筆 integrity rollback
- **AND** 來源失配、非唯一或人工線失效時 SHALL 沿既有 needs-review／disabled 契約處理，不得無條件清除問題或套用舊權限

#### Scenario: 診斷重建失敗不得留下半套狀態

- **WHEN** 規劃或提交人工正式線時，構件診斷重建發生例外、不完整結果或 revision／fingerprint 過期
- **THEN** 系統 SHALL 以 integrity failure 拒絕整筆 staged mutation，WCS result、投影、構件連接、舊問題、人工決策、確認及候選點 SHALL 保持提交前狀態
- **AND** MUST NOT 出現舊 geometry 配已清除錯誤，或新 geometry 配未更新的 diagnostics

#### Scenario: Affected 但未完成重驗不得清舊診斷

- **WHEN** S1、S2、S3 都因 target Waler formalization 屬 AffectedMemberSet，S1／S2 已完整重驗，但 S3 的 structured rebuild 缺必要 outcome 或發生 integrity failure
- **THEN** S3 MUST NOT 僅因 affected membership 進入 ReevaluatedMemberSet 或授權清除其 old finalization failure
- **AND** 系統 SHALL 拒絕整筆 staged mutation，全部 committed Waler／connections／diagnostics／Problems／ReviewItems／manual decision／confirmations／candidate state 保持，MUST NOT 提交 S1／S2 新狀態配 S3 舊狀態

#### Scenario: 完整重驗但目前仍非法會更新理由

- **WHEN** 某 affected Strut 已完成全部適用 current assessment，結果為另一端仍 provisional、terminal ambiguity 或 finite geometry invalid，且 old stale finalization reason 可唯一歸屬並屬已被本次評估取代的 family
- **THEN** 該 member SHALL 屬 ReevaluatedMemberSet，其符合條件的 old failure SHALL 進入 ReplaceableDiagnosticSet 並由 current reason 取代
- **AND** current blocker SHALL 維持 `can_import == false`，合法 manual formal line SHALL 可一起提交，MUST NOT 因 current invalid 而沿用過期理由

#### Scenario: 完整成功才真正沒有 current blocker

- **WHEN** affected member 已完整重驗、所有適用既有 connection gates 成立，且其 old stale failure 符合唯一 ownership／producer-family／完整 truth replacement 條件
- **THEN** 可取代的 old finalization failure SHALL 消失，current diagnostic set 對該已解決 connection failure SHALL 為空，MUST NOT 產生替代 connection blocker
- **AND** 其他 retained diagnostic 的既有 severity／Review semantics SHALL 持續適用，不能推論全案必定可匯入

#### Scenario: Diagnostic provenance 不唯一時不猜測刪除

- **WHEN** S1／S2 的 current member assessments 已完整，但一筆 old diagnostic 的 provenance 不足，無法唯一歸屬於某個 normalized complete member/source identity 或確認本次 producer／family
- **THEN** S1／S2 SHALL 仍可屬 ReevaluatedMemberSet，該 old diagnostic MUST NOT 進入 ReplaceableDiagnosticSet，全部原欄位及 severity SHALL 保留
- **AND** 系統 MUST NOT 依 code、文字、任一 handle 交集或顯示 ID 猜配 owner；其他可唯一歸屬且完整重驗的 diagnostics SHALL 正常投影
- **AND** 沒有其他 integrity failure 時可依既有原子契約提交，`can_import` SHALL 依保留 diagnostic 及 current blockers 的既有語意決定

#### Scenario: 同碼但 producer／role 不同不得取代

- **WHEN** 同時存在 Strut、Brace、Waler/global 的 `WALER_CONTACT_FINALIZE_FAILED`，或有相同 role／code 但無法確認屬本次 assessment producer／family 的訊息
- **THEN** 只有 role、producer／family、normalized complete owner identity 與本次完整 reevaluation scope 唯一一致，且 old truth 已被完整取代的 member diagnostic 才 SHALL 進入 ReplaceableDiagnosticSet
- **AND** 其他同碼訊息 SHALL 原樣保留，code equality MUST NOT 建立 ownership 或 replacement authority

#### Scenario: Two IDs are not complete assessment

- **WHEN** formalization 後 Strut 的 `from_waler`／`to_waler` 均非空，但 current finite-intersection、高程、長度、uniqueness／competition 任一適用既有 gate 不成立或尚未完整評估
- **THEN** 系統 MUST NOT 僅由兩端 ID 宣稱完整 assessment 或 current valid
- **AND** 若完整 assessment 已確認 gate 不成立，member SHALL 屬 ReevaluatedMemberSet 且產生 current blocker；若必要 assessment 尚不完整，SHALL 依 integrity failure 整筆 rollback
- **AND** Old diagnostic replacement SHALL 只依 complete assessment 與 ReplaceableDiagnosticSet 條件決定
