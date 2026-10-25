# Spec Delta

## 閱讀導航

- **必讀**：「只解除被人工裁決取代的問題」；定義複合來源診斷何時必須消失、何時仍須保留。
- **必讀**：「正式化後必須原子重建下游結果」；定義 diagnostics、Review items與 `can_import` 必須和人工正式線在同一 staged transaction更新。
- **條件式閱讀**：修改 Pause／Resume、source restore或manual replay時，閱讀兩個 Requirements中的 replay／atomic scenarios，並對照主規格「人工裁決必須可安全保存與重驗」。
- **可先跳過**：人工修補工具版面、寬度／材料、W14 envelope幾何與自動 Waler recognition；本 delta不修改這些契約。

## MODIFIED Requirements

### Requirement: 只解除被人工裁決取代的問題

人工正式化成功後，系統 SHALL 只移除或取代目標 exact source identity 上、其 producer cause 已由人工 engineering／contact line authority 完整解決的 `WALER_ENVELOPE_AMBIGUOUS`、`WALER_ENVELOPE_UNRESOLVED`、`WALER_CONTACT_FACE_AMBIGUOUS` 與 `WALER_CONTACT_FACE_UNRESOLVED` Waler-role blocking diagnostics。人工正式線 SHALL 保留可追溯的 provenance，讓 Review 可辨識其不是 automatic contact-face finalization 的結果。

四個 code 是受限 disposition allowlist，不是 code-only suppression。Envelope ambiguity／unresolved 的人工取代只表示人工線成為唯一 engineering／contact line，不得虛構可靠 envelope、source width或材料證據。Waler-role contact-face ambiguity／unresolved 的人工取代只表示不再需要 automatic side evidence選擇contact face；若 current evidence兩側衝突或不存在，`support_normal_world`仍可為unknown。相同`WALER_CONTACT_FACE_UNRESOLVED`若由Strut／Brace terminal producer表示零長度軸、selected identity無合法交點或其他member terminal cause，MUST NOT因code相同而被移除。

當Waler-role contact-face診斷同時定位目標Waler identity與提供terminal／side evidence的Strut或Brace sources時，系統 MUST 將唯一exact Waler視為diagnostic subject，related member sources只作該producer outcome的context。只有subject唯一等於目標Waler且cause確實被manual authority取代時，legacy message才 SHALL 不進入提交後結果。系統 MUST NOT只以任意source handle交集判斷取代範圍；無法唯一證明subject或cause時，系統 MUST保留問題或使staged mutation以integrity failure拒絕，不得猜測刪除。

Current-state diagnostic rebuild與legacy message disposition MUST分開。Terminal、connection、association、overlap、duplicate、zero-length、minimum-length及其他current producers SHALL先依人工線與目前active facts產生目前診斷；legacy disposition不得刪除這些新結果，也不得用舊Waler contact blocker代替新的member問題。來源重疊、`WALER_OVERLAP_COMPETITION`、`AMBIGUOUS_WALER_CONNECTION`及其他不由人工線直接解決的診斷 MUST依目前facts保留或重新產生。人工正式線 MUST NOT用來挑選competing identity winner。

此 Requirement屬於 DXF Review Engineering Hard Constraint；它修正正式工程truth與blocking diagnostics的一致性，不改變自動 recognition、terminal candidate或overlap工程規則。

#### Scenario: Envelope ambiguity 被人工線取代

- **WHEN** 目標 Waler 唯一阻擋是同一 exact source 的 envelope／contact-face ambiguity，且人工正式化成功
- **THEN** 對應的 envelope／contact-face blocking diagnostic SHALL 不再阻止匯入
- **AND** Review SHALL 顯示該 Waler 已由人工選線形成 formal line

#### Scenario: 帶有相關支撐來源的舊接觸面診斷被取代

- **WHEN** 一筆 `WALER_CONTACT_FACE_UNRESOLVED` 或 `WALER_CONTACT_FACE_AMBIGUOUS` 同時定位目標 provisional Waler與提供側向證據的Strut／Brace sources
- **AND** 使用者對該 exact Waler成功提交人工正式線，使該線成為 canonical formal contact face
- **THEN** 以舊 provisional／automatic contact outcome為原因的該筆 blocker SHALL 不再出現在提交後Review
- **AND** related member sources的存在 MUST NOT使舊 blocker被保留

#### Scenario: 四種Waler-role automatic outcome的cause由人工線取代

- **WHEN** 目標exact Waler分別具有`WALER_ENVELOPE_AMBIGUOUS`、`WALER_ENVELOPE_UNRESOLVED`、`WALER_CONTACT_FACE_AMBIGUOUS`或`WALER_CONTACT_FACE_UNRESOLVED`，且每筆皆為該Waler的automatic envelope／contact-face outcome
- **AND** 使用者成功提交合法人工正式線
- **THEN** 對應舊Waler-role blocker SHALL不再阻止該Waler成為manual formal contact face
- **AND** 系統 MUST NOT因此建立不存在的envelope、width、support normal或terminal identity

#### Scenario: Member terminal producer的同code不得被清除

- **WHEN** `WALER_CONTACT_FACE_UNRESOLVED`由Strut或Brace terminal producer表示member軸退化、selected identity無合法交點或其他current terminal cause
- **THEN** 人工正式化Waler MUST NOT只因code相同而移除該member-role diagnostic
- **AND** 該問題 SHALL依人工線重建後的目前facts保留、改寫為目前producer結果或消失

#### Scenario: 重建後仍成立的構件問題重新產生

- **WHEN** 目標 Waler人工正式化成功，但以人工線重建後相關Strut／Brace仍有terminal identity、未連接或其他獨立問題
- **THEN** 系統 SHALL以重建後目前facts產生對應diagnostic並維持其既有blocking semantics
- **AND** MUST NOT重播已被人工contact-line authority取代的舊Waler contact-face blocker來代表該構件問題

#### Scenario: 重疊與 terminal identity 問題仍保留

- **WHEN** 人工正式化的 Waler 同時參與 source overlap、overlap competition 或 member terminal identity ambiguity
- **THEN** 系統 SHALL 依重建後 facts 保留對應問題與 blocking semantics
- **AND** MUST NOT 因目標 Waler 已 formal 就選擇任一 competing identity

#### Scenario: 不能唯一歸屬的複合診斷不得猜測刪除

- **WHEN** 一筆 allowlisted code的診斷涉及多個Waler source identities，且目前facts無法唯一證明其subject就是此次正式化的exact Waler
- **THEN** 系統 MUST NOT因任一source handle與目標相交就移除該診斷
- **AND** staged formalization SHALL保留該問題或依既有validation失敗，避免隱藏其他Waler或identity competition

#### Scenario: Legacy disposition不得取代current diagnostic rebuild

- **WHEN** 舊Waler automatic outcome已由人工線取代，但人工線重建後產生新的member terminal、connection或association problem
- **THEN** 系統 SHALL移除被取代的舊Waler outcome並保留新current problem
- **AND** MUST NOT以刪除allowlisted legacy message宣稱整體rebuild已完成

#### Scenario: 其他來源的問題不受影響

- **WHEN** 使用者只正式化 Waler A，而 Waler B 或其他 member 仍有獨立錯誤
- **THEN** B 與其他 member 的 diagnostics、formal state 及 completion eligibility SHALL 依自身 facts 維持

#### Scenario: Y29 舊版 fixture 的 S1 與 W5 stale blocker 不得殘留

- **WHEN** 從目前核准的Y29舊版fresh result建立受控stale前置狀態，使S1 source `D7`暫存對W5 source `211`的舊topology／connection，且兩者共同定位一筆舊`WALER_CONTACT_FACE_UNRESOLVED`
- **AND** W5的人工正式線通過validation並成功commit
- **THEN** 提交後W5 SHALL為formal，S1 terminal／connection SHALL依人工線與目前fixture facts重建，而非沿用受控stale狀態
- **AND** 舊的S1／W5 contact-face blocker MUST NOT繼續顯示；目前fixture中S1對W1的連接及terminal ambiguity等仍實際成立的獨立問題 MAY保留

### Requirement: 正式化後必須原子重建下游結果

人工正式化 SHALL 是單一 staged Review mutation。系統 MUST先以選定WCS line建立staged result，丟棄或取代以provisional axis建立的舊terminal evidence／relations，再以人工線作為contact face重建Strut／Brace structured terminal topology、connections、candidate points、component associations、double-support eligibility、Waler contact review baseline、formal Brace adjustment baseline、validation diagnostics、Review items與`can_import`。只重算`from_waler`／`to_waler`或只刪除舊diagnostic，不構成完整重建。所有downstream consumer MUST使用同一條人工正式線，不得各自重新選擇envelope、outer face或provisional axis。

Validation diagnostics SHALL由重建後的current terminal／connection／association facts產生；正式化前以provisional axis、未選envelope interpretation或未完成automatic contact finalization建立的舊diagnostic集合不得直接併入提交後結果。候選點與CAD人工線、interactive formalization、合法manual replay、same-fingerprint Resume及exact source restore只要提交相同人工decision，MUST使用相同downstream rebuild與diagnostic contract。

合法人工decision對其exact Waler的contact line具有最高authority。Fresh automatic recognition MAY先建立目前source／member baseline，但只要manual decision的fingerprint／lifecycle、exact subject與人工線重驗成功，系統 MUST最後套用manual line並維持`manual_repair`；automatic outcome MUST NOT為同一Waler重新選面、因automatic winner不同而否決人工線、或覆寫人工幾何。Changed-content compatible recovery、exact subject不存在或人工線validation失敗仍 SHALL依既有needs-review／disabled contract處理，不構成automatic authority高於manual authority。

支撐側 SHALL 由重建後的 current terminal evidence依既有 unique-first precedence判斷，並由 authoritative member body位於人工接觸線哪一側導出 `support_normal_world`；人工線本身就是接觸面，支撐側只決定法向，不再選擇另一條外側面。若 authoritative evidence分布在兩側或完全沒有可靠 evidence，`support_normal_world` SHALL 為 unknown。unknown MUST NOT 使人工正式化失效，但後續背填／寬度調整 MUST 依既有 `WALER_SUPPORT_SIDE_UNKNOWN` 原子阻擋，不得猜測方向。

連到該 Waler且已建立完整正式連接的 Brace SHALL 以人工接觸線重建 immutable adjustment baseline。後續調整該 Waler時，Brace SHALL 沿用既有 rigid-translation規則；若支撐側 unknown或 rigid translation無合法解，整次 adjustment MUST 失敗且 Waler、Brace、review baseline與manual override狀態不變。

系統 MUST區分mutation integrity failure與合法current Review blocker。Target／人工線不合法、revision或fingerprint stale、structured rebuild例外或不完整、staged projection無法完成等integrity failure MUST拒絕整筆mutation並保留提交前state。相反地，若重建本身完整，但current facts仍產生terminal identity ambiguity、overlap competition、未連接、association failure或其他合法blocker，系統 SHALL提交已驗證的manual formal line及完整current result，並以該blocker維持`can_import == false`；不得因blocker存在回復舊provisional geometry。

只有全部integrity validation成功時，系統才 SHALL原子採用新的WCS result、projected result、人工decision與confirmation invalidation。使用者取消或stale-plan validation失敗時 MUST丟棄staged state。正式Project input、Solver result、Solver memory與候選cache MUST保持不變，直到使用者依既有Review completion流程完成匯入。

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
