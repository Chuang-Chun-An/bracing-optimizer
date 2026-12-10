# dxf-waler-engineering-line-repair Specification

## Purpose

本 capability 定義 DXF Review 中已形成 provisional Waler 的使用者，如何以候選點或 CAD 指定工程線作出明確、可追溯的人工裁決，將通過驗證的線正式提交為該 Waler 的工程線與接觸線，同時保留其他獨立工程問題。

## 閱讀導航

- **P0 現在必讀**：「正式化後必須原子重建下游結果」、「人工修補必須是明確且合格的操作」與「未解決來源採用 CAD 線後建立一支 Waler」；確認人工線、source occupancy、一來源一構件、構件連接與問題投影一致。
- **P1 實作前閱讀**：「人工修補必須是明確且合格的操作」、「人工採用線成為唯一正式幾何 truth」與「只解除被人工裁決取代的問題」；三者共同定義正式化邊界。
- **P2 需要時再讀（條件式閱讀）**：修改材料自動配對時閱讀「寬度與材料不得由人工線猜測」；修改 Pause／Resume、排除／復原或 recovery 時閱讀「人工裁決必須可安全保存與重驗」；查 fixture acceptance 時閱讀「Y29 W14 可由人工選線完成幾何修補」。
- **可先跳過**：上述與目前工作無關的條件式段落，以及 Waler Solver scoring、Global Waler candidate generation、DXF result export 與一般 formal Waler 自動辨識；本 capability 不修改這些行為。

## Requirements

### Requirement: 人工修補必須是明確且合格的操作

系統 SHALL 對下列兩種且僅有一個 exact source identity 的目標提供 Waler 人工修補：已形成 Review member、目前 `contact_face_state == "provisional"` 的 Waler，或已滿足 `contact_face_state == "formal"` 與 `engineering_line_authority == "manual_repair"` 而要重新採用另一條線的 Waler；以及角色為 Waler、仍為 active、未排除、source baseline facts 完整、且沒有任何競合 durable Waler engineering subject 佔用的 unresolved root source。競合 subject SHALL 包括 visible member、hidden split parent、split child／leaf、missing／orphan split lineage、pending 或 invalid manual subject、requires-review／quarantined subject、lineage-owned／conflicting catalogue subject 及 double-Waler subject；只有 qualified source geometry 的 catalogue entry MUST 視為 supporting fact 而非 member authority。「沒有 visible member」本身 MUST NOT 視為可 source-create。既有 member 的工具 SHALL 位於 DXF Review 的「修改工具」；unresolved source SHALL 使用與既有 member 相同的「從 CAD 指定工程線」入口，不得要求使用者選擇「取代既有辨識」或「由來源建立 Waler」。候選點區與 Preview MUST NOT 顯示會直接建立 formal authority 的動作。

既有 member 的圍令正式化工具 SHALL 提供互斥的「線的來源」單選：「點位清單」與「已讀取的 CAD 線」，且開啟時 MUST 預設為「點位清單」。選擇點位清單時，工具 SHALL 顯示目標 Waler 的 point list，讓使用者分別從對應合法點位中選擇起點與終點，並以該 Waler 目前 `selected_start_point_id` 與 `selected_end_point_id` 作為預設；若兩個 IDs 均能解析為合法端點，即使使用者不改選也 SHALL 可直接採用。只有目標 member 的 point list 中存在同一批最新、分別適用於 start 與 end 的 CAD 人工端點時，「已讀取的 CAD 線」才 SHALL 可選；否則該選項 MUST 停用。unresolved source 沒有 member point list，MUST 只以綁定該 exact source 的最新 CAD 線作為可採用輸入，且 MUST NOT 猜測或合成候選點來模擬既有 member。

正式化流程 SHALL 只有一個明確採用動作。只有使用者執行該動作時，系統才 SHALL 依當下來源建立 Waler engineering-line repair plan 並立即嘗試 commit：既有 member 的點位清單 MUST 以所選起終點及 `manual_candidate_points` 建立；既有 member 或 unresolved source 的已讀取 CAD 線 MUST 以綁定目標的最新 CAD pair 及 `cad_manual` 建立。各路徑 MUST 使用相同的 eligibility、geometry validation、revision／fingerprint guard、atomic commit、diagnostic replacement 及 downstream rebuild contract。來源與點位選擇均為尚未提交的 Presentation state；讀取 CAD 線 MAY 依既有 member contract 更新 candidate-point state，但在明確採用成功前 MUST NOT 建立或取代 formal engineering line、member identity、manual formalization decision、diagnostic disposition 或 authority。關閉視窗或取消採用 MUST NOT 產生這些正式化效果。

主 Review 的「選起點」、「選終點」與「套用選取點」SHALL 維持一般幾何編輯語意；Preview 若提供「選起點／選終點」，MUST 使用相同 generic selection flow。「套用選取點」對 provisional Waler 只更新暫定工程線並依目前 facts 重建 Review projection，MUST NOT 建立 formal authority；對已 `manual_repair` 正式化的 Waler 則 MUST 在任何 Workflow mutation 前拒絕，提示使用者改用修改工具的「圍令正式化」，並保持完整 live Review state 不變。一般問題確認、選取 Review item、Preview 點選、hover、只讀顯示或 temporary line 亦 MUST NOT 正式化 Waler。

「從 CAD 指定工程線」接收的 CAD event MUST 經一次性 repair request 綁定啟動時選定的 member 或 unresolved source。request MUST 包含 repair purpose、目前 APP session identity、不可重用的 request identity、單調遞增 generation 與 expected Waler role；APP MUST 將該 request 綁定 exact source target、Review revision、來源 fingerprint 與 subject occupancy snapshot。CAD event MUST 回帶相同 request identity／generation 及 Waler role；`event_id`、目前 selection、幾何相近或下一個 Waler event 均不得單獨作為 target binding。main update、cancel、未標示 repair purpose、其他 role、其他 request、舊 generation 或 APP restart 前的 event MUST NOT 被消費為 Waler 工程線。若讀線後 selection、target、revision、fingerprint、occupancy 或 CAD pair 改變，request 與 draft MUST 失效；採用 MUST 拒絕並要求重新指定，不得靜默切換目標或線，且 live Review state MUST 完全不變。

採用前工具內容與確認訊息 MUST 明確顯示：「此線將作為圍令接觸面（支撐頂到的面），不是圍令中心線」。提交前系統 MUST 驗證目標 exact source identity 仍存在且唯一、角色仍為 Waler、來源仍 active 且未排除；若是既有 member，該 Waler 必須仍唯一對應 exact source，選定起終點均存在於其 point list 且適用於對應端點。若是 unresolved root，系統 MUST 再次確認競合 engineering subject 數仍為零、baseline source facts 完整且互相一致、exact-root elevation owner／group 唯一且可用；不得以 ReviewItem 顯示資料、implicit elevation 0、歷史 group 值或 constructor 預設補足缺失 authority。所有路徑的座標 MUST 為有限 WCS 值、線長符合既有 Waler 最小構件長度、工程線通過既有 hard validation，且 Review revision、來源 fingerprint 與修補基準仍未過期。任何通過既有 validation 的合法線均 MAY 被採用，不得新增「必須位於 source envelope 外側邊」的條件。

若正常 repair-eligible Waler 的目前 selected endpoint IDs 無法解析為 point list 中的合法起終點，系統 MUST 拒絕以猜測、最近點或隱含 live mutation 補足預設，並向使用者說明需重新整理或修正 Review 資料。採用時的 plan 建立、staged rebuild、提交前重驗或 commit 任一步驟失敗，系統 MUST 保留操作前完整 live Review state；provisional Waler 維持原暫定線，既有 `manual_repair` Waler 的舊 formal line 與 authority 在新 commit 成功前保持不變，unresolved source 維持沒有 Waler member，且不得留下 partial formal state。

此 Requirement 屬於 DXF Review Engineering Hard Constraint；它不放寬自動 recognition tolerance、候選資格或其他工程規則。

#### Scenario: 修補工具只對合格圍令出現

- **WHEN** 目前選取項目唯一對應一支 provisional Waler，或一支 `engineering_line_authority == "manual_repair"` 的 formal Waler
- **THEN** DXF Review 修改工具 SHALL 顯示可開啟的「圍令正式化」
- **AND** automatic formal Waler、其他角色、無唯一 member 或不合格來源 MUST NOT 取得該工具入口

#### Scenario: 未解決來源使用同一個 CAD 入口

- **WHEN** 目前選取項目是 active、未排除、baseline facts 完整、且沒有任何競合 durable Waler engineering subject 的唯一 Waler root source
- **THEN** DXF Review SHALL 啟用既有「從 CAD 指定工程線」入口
- **AND** 系統 MUST NOT 顯示「取代既有辨識」或「由來源建立 Waler」的操作選擇

#### Scenario: 工具預選目前線端點

- **WHEN** repair-eligible Waler 的目前 selected 起終點 IDs 均存在於 point list 且分別適用於 start 與 end
- **THEN** 工具 SHALL 預選該 pair
- **AND** 使用者 SHALL 可不改點直接按「採用正式圍令」

#### Scenario: 工具選擇線的來源

- **WHEN** 使用者開啟 repair-eligible Waler 的圍令正式化工具
- **THEN** 工具 SHALL 顯示互斥的「點位清單」與「已讀取的 CAD 線」來源選項，並預設點位清單
- **AND** 不論選擇哪個來源，工具 SHALL 只提供一個「採用正式圍令」按鈕

#### Scenario: 未解決來源沒有點位清單模式

- **WHEN** 使用者為尚未形成 member 的 Waler source 指定 CAD 工程線
- **THEN** 明確採用流程 SHALL 只使用綁定該 source 的最新 CAD 線
- **AND** MUST NOT 顯示或建立虛構的 member point list

#### Scenario: 以既有候選點正式採用暫定線

- **WHEN** 使用者在圍令正式化工具為 eligible provisional Waler 選定合法起終點，並明確按「採用正式圍令」
- **THEN** 系統 SHALL 以 `manual_candidate_points` 建立待提交的人工正式化 decision
- **AND** SHALL 使用既有 repair validation、commit 與 downstream rebuild contract
- **AND** 工具外的一般「套用選取點」MUST NOT 產生相同 authority effect

#### Scenario: 以 CAD 工程線正式採用

- **WHEN** 使用者已由一般流程為 eligible Waler 讀取合法 CAD 工程線，但尚未按「套用選取點」
- **AND** 使用者在圍令正式化工具選擇「已讀取的 CAD 線」並按「採用正式圍令」
- **THEN** 系統 SHALL 以 `cad_manual` 建立人工正式化 decision
- **AND** MUST 使用與點位清單路徑相同的正式化 validation、commit、診斷取代與 downstream rebuild contract

#### Scenario: 沒有同member CAD線時停用選項

- **WHEN** 既有 Waler 的 point list 沒有同一批最新且分別適用於 start 與 end 的 CAD 人工端點，或 unresolved source 沒有綁定自己的最新 CAD pair
- **THEN** 該目標的 CAD 線採用動作 MUST 停用
- **AND** 其他 member 或 source 的 CAD 線 MUST NOT 使該動作可用

#### Scenario: 工具開啟後CAD線更新

- **WHEN** 工具開啟後，目標原有 CAD pair 被新讀取的 CAD 線取代
- **AND** 使用者在舊工具視窗嘗試採用 CAD 線
- **THEN** 系統 MUST 拒絕並顯示「CAD 線已更新，請重新開啟圍令正式化」或同等明確訊息
- **AND** MUST NOT 自動採用新線或舊線，且 live Review state MUST 完全不變

#### Scenario: 採用與目前暫定線相同的候選

- **WHEN** eligible provisional Waler 的目前線已對應 point list 中的合法 selected pair，且使用者在工具內維持預設後明確執行採用
- **THEN** 系統 SHALL 將這次動作視為有效人工裁決
- **AND** MUST NOT 因 geometry 未改變或原 selection source 為 `auto` 而保留 provisional 狀態
- **AND** 這次明確工具採用 SHALL 記為 `manual_candidate_points`

#### Scenario: W14 不改點即可直接採用

- **WHEN** Y29 W14 source `58D` 由自動辨識建立目前 `line_1`，其目前起終點分別對應 point list 的 `P01` 與 `P02`
- **THEN** 圍令正式化工具 SHALL 預選 `P01` 與 `P02`
- **AND** 使用者不改點按「採用正式圍令」時 SHALL 可成功建立 `manual_candidate_points` repair plan 並正式化 W14
- **AND** 工具 MUST NOT 為此流程新增 synthetic point 或先修改 live provisional line

#### Scenario: 一般確認不得正式化

- **WHEN** 使用者只確認問題、選取 Preview 項目、查看 provisional line 或執行一般「套用選取點」，沒有執行圍令正式化的明確採用動作
- **THEN** Waler SHALL 維持既有 authority 狀態
- **AND** 原 blocking diagnostics SHALL 依一般幾何編輯後目前 facts 維持或重建，但不得因 formal authority 被移除

#### Scenario: 已正式化Waler的一般套用被拒絕

- **WHEN** `engineering_line_authority == "manual_repair"` 的 formal Waler 執行一般「套用選取點」
- **THEN** 系統 MUST 拒絕並提示改用修改工具的「圍令正式化」
- **AND** live Review geometry、revision、manual decision、confirmations、diagnostics 與 downstream state MUST 完全不變

#### Scenario: Preview 選點仍是一般幾何編輯

- **WHEN** Preview 提供「選起點」與「選終點」controls
- **THEN** 這些 controls SHALL 使用與主 Review 相同的一般 pending selection 與「套用選取點」流程
- **AND** Preview MUST NOT 顯示或觸發「採用正式圍令」

#### Scenario: 預覽與確認說明接觸面語意

- **WHEN** 使用者準備採用 Waler 人工工程線
- **THEN** 工具內容與採用確認 SHALL 顯示「此線將作為圍令接觸面（支撐頂到的面），不是圍令中心線」
- **AND** 系統 MUST NOT 將讀取 CAD 線或一般「套用選取點」描述成已正式採用

#### Scenario: 重新採用另一條人工線

- **WHEN** Waler 已由 `manual_repair` 正式化，而使用者在工具內選擇另一個合法 point pair
- **THEN** 工具選擇期間舊 formal line 與 authority SHALL 保持不變
- **AND** 只有明確採用且新 repair commit 成功時，新 decision SHALL 原子取代舊人工正式線與 downstream baseline
- **AND** 系統 MUST NOT 先降回 provisional 或在 Presentation 保存 repair plan

#### Scenario: 已正式化Waler改用CAD線重新採用

- **WHEN** `manual_repair` Waler 已有舊 formal line，且使用者在工具選擇同 member 最新 CAD 線後明確採用
- **THEN** 舊 formal line 與 authority SHALL 保持不變直到 `cad_manual` repair commit 成功
- **AND** 成功時新 CAD 線 SHALL 原子取代舊正式線，失敗時完整 live Review state MUST 保持不變

#### Scenario: Stale 或不合法修補不改變狀態

- **WHEN** 使用者取消工具，選定 pair 不合法，或採用因 target identity、fingerprint、revision、point list、geometry 或 staged rebuild 驗證失敗而被拒絕
- **THEN** 系統 MUST 保留操作前完整 WCS Review result、confirmations、diagnostics 與 manual decision
- **AND** provisional Waler MUST 保留原暫定線，既有 manual formal Waler MUST 保留舊 formal line，unresolved source MUST 維持沒有 member
- **AND** MUST NOT 留下 partial formal authority、混合 diagnostics 或半套 downstream state

#### Scenario: CAD request 精確綁定來源目標

- **WHEN** 使用者對 Source A 啟動 repair request，之後選取 Source B，但 CAD 回傳仍帶 Source A request 的 session、request identity 與 generation
- **THEN** 該 event MUST 只可能成為 Source A 的 draft，且因目前 target 已改變而失效
- **AND** Source B MUST NOT 因目前 selection、幾何相近或 event type 相同而認領該線

#### Scenario: APP 重啟後舊 repair event 無效

- **WHEN** TEMP 中殘留上一個 APP session 建立的 tagged repair event，而新的 APP session 尚未對該 event 建立 active request
- **THEN** 系統 MUST 拒絕該 event 作為 member 或 source 的 CAD 工程線
- **AND** MUST NOT 因 watcher 的記憶體 `last_event_id` 重設而採用舊 event

#### Scenario: 只接受目前 generation

- **WHEN** 同一目標先後建立 generation N 與 N+1 的 repair requests，而 CAD 回傳 generation N 的 event
- **THEN** generation N event MUST 失效且不得形成可採用 draft
- **AND** 只有仍 active 的 N+1 request 可接收其 matching event

#### Scenario: 錯誤 purpose 或 role 不改變 repair state

- **WHEN** pending event 是 main update、cancel、未標 repair purpose 或非 Waler role
- **THEN** DXF Waler repair MUST NOT 消費它作為工程線
- **AND** live Review、active request 及現有 draft MUST 保持既有語意，不得誤提交

### Requirement: 未解決來源採用 CAD 線後建立一支 Waler

當使用者對合格 unresolved Waler root source 明確採用綁定該來源的 CAD 工程線時，系統 SHALL 以「一個 pristine root source 建立一支構件」為本次操作的 Engineering Hard Constraint。合格來源 MUST 為 active、未排除、具有唯一 exact root identity 與完整 baseline facts，並且沒有 visible、hidden、split、orphan、manual、requires-review、quarantined、lineage-owned／conflicting catalogue、double-Waler 或其他競合 engineering subject。若上述條件成立，staged result SHALL 建立且僅建立一支 root Waler；任何競合 subject 或 cardinality 變化都 MUST 拒絕 source-create，不得在 commit 時自動改成更新某支 member，不得要求使用者選擇 create／replace，也不得拆分、合併或改綁來源。

baseline facts MUST 足以唯一提供 role、完整 source handles、source layer、entity types、建立所需的 source geometry／provenance 與可用的 exact-root elevation owner／group。人工 CAD 線 SHALL 只提供 formal engineering／contact line 與其 WCS endpoint provenance，不得被當成 source membership、transform、path order、world Z、width、material、elevation 或 split authority。無法安全提供必要 facts 時，系統 MUST 回報缺少或衝突項目並保持 unresolved。若來源沒有可靠寬度，Waler SHALL 保持明確的 unknown width state；若沒有材料證據，材料 SHALL 保持 unspecified，後續是否阻擋依既有 validation，不得用猜測值讓交易通過。

已排除來源 MUST NOT 直接使用「從 CAD 指定工程線」。使用者 SHALL 先完成既有「復原此來源」提交，復原成功後重新計算 subject occupancy 與 baseline eligibility，再重新選取來源並建立新的 CAD request；復原本身 MUST NOT 建立 Waler、沿用舊 request／draft 或留下人工工程線 decision。

staged result SHALL 依新的 formal engineering／contact line 與目前 facts，針對全部目前 Strut／Brace 與 staged Waler contact lines重新發現 affected members，並完整重建terminal topology、connections、candidate points、associations、double-support eligibility、contact review、Brace baseline、diagnostics、ReviewItems與`can_import`。affected discovery MUST 能納入原本未連接、但會與新Waler形成unique或ambiguous relation的member，不得只搜尋舊`from_waler/to_waler`。舊來源錯誤、舊線與舊provisional topology造成的關係或diagnostics MUST由新結果取代，不得與新狀態混合。

新member ID MUST在staged result中依目前所有工程member ID取得不衝突值；plan或rebuild失敗不得消耗live ID。commit成功後，member-based candidate store與Review projection MUST從committed result重建，不得以不存在的synthetic source member作為持久owner。

若request、目標、來源版本、subject occupancy、baseline facts、elevation owner、幾何或重建完整性驗證失敗，或staged result發生例外、缺少必要產物或內部不一致，系統 MUST拒絕並原子保留操作前狀態。若完整重建成功，但目前新線仍產生terminal ambiguity、overlap、unconnected、association、contact review或其他既有合法Review blocker，系統 SHALL提交新的manual formal Waler與完整新結果、顯示新的錯誤並令`can_import == false`；這些目前有效的blockers MUST NOT被當成mutation integrity failure，也不得為了提交而隱藏。

#### Scenario: Pristine 未解決來源建立一支圍令

- **WHEN** active、未排除、baseline facts 完整的 Waler root source 沒有任何競合 engineering subject，且使用者明確採用綁定該 source 的合法 CAD 工程線
- **THEN** 系統 SHALL 在 staged result 建立且僅建立一支 exact-source Waler
- **AND** 成功 commit 後該 Waler SHALL 具有 `manual_repair` authority 與該 CAD 線所定義的唯一 formal engineering／contact line

#### Scenario: Hidden parent 阻止 root source-create

- **WHEN** exact root 沒有 visible Waler，但 split lineage 仍保留 hidden parent
- **THEN** 系統 MUST 將該 root 視為已被 engineering subject 佔用並停用 source-create
- **AND** MUST 提示先依既有 split lifecycle恢復或取消，不得建立新的root Waler

#### Scenario: Split child 或 leaf 阻止 root source-create

- **WHEN** exact root 的任一 split child／leaf仍存在，不論目前visible children數量為一支或多支
- **THEN** root source-create MUST拒絕
- **AND** existing split member SHALL仍可依原本member + split subject入口修補，不得被本change停用

#### Scenario: Missing 或 orphan split subject 阻止建立

- **WHEN** split operation、node input、source catalogue或recovery state仍引用exact root，但對應child／parent member缺失
- **THEN** 系統 MUST將其視為orphan subject occupancy並拒絕source-create
- **AND** MUST NOT以「目前沒有member」重建root或猜測遺失child

#### Scenario: Invalid manual 或 requires-review subject 阻止建立

- **WHEN** exact root已有無法唯一解析的manual override、requires-review或quarantined subject
- **THEN** source-create MUST拒絕並保留該待處理subject
- **AND** 使用者 MUST先取消、修復或完成既有decision，不得用新root Waler洗掉問題

#### Scenario: Split 完整取消後重新判斷

- **WHEN** split cancel已commit且operation、child inputs、active／hidden subjects均完整移除
- **THEN** 系統 SHALL重新計算root occupancy與baseline eligibility
- **AND** 只有沒有其他競合subject時，新的source-create request才可建立

#### Scenario: Plan 後出現 split subject

- **WHEN** unresolved-source plan建立後、commit前，exact root新增split child、hidden parent、manual subject或其他occupancy
- **THEN** commit MUST將舊plan判為stale並完整拒絕
- **AND** MUST NOT自動更新新subject或另外建立root Waler

#### Scenario: 同來源出現多支圍令時拒絕

- **WHEN** 採用或commit時exact source對應多支member或不唯一subjects
- **THEN** 系統 MUST將狀態視為不一致並拒絕整次修補
- **AND** MUST NOT猜測要更新的member、刪除其中一支或建立新member

#### Scenario: 排除來源必須先復原

- **WHEN** Waler source 目前處於 excluded 狀態
- **THEN** 「從 CAD 指定工程線」MUST 不可用並提示先執行「復原此來源」
- **AND** 復原成功 SHALL 只恢復來源的 active 狀態，不得自動建立 Waler

#### Scenario: 復原使其他 subject 重新出現

- **WHEN** source restore後recognition、split replay、manual decision或elevation binding使exact root不再pristine
- **THEN** 系統 MUST依新current state停用source-create或改提供既有member工具
- **AND** restore前的request、CAD draft與plan MUST失效

#### Scenario: Baseline source facts 不完整時拒絕

- **WHEN** exact source缺少或衝突於role、完整handles、layer、entity types、必要source geometry／provenance或其他constructor所需facts
- **THEN** 系統 MUST回報缺少／衝突facts並保持source unresolved
- **AND** MUST NOT以ReviewItem顯示資料、CAD line或通用constructor預設建立Waler

#### Scenario: Elevation owner 不可用時拒絕

- **WHEN** exact root elevation owner／group缺失、不唯一、指向child／alias、或狀態為`requires_review`／`disabled`
- **THEN** source-create MUST拒絕且不得使用implicit 0或歷史group值
- **AND** live elevation records與Review state MUST保持不變

#### Scenario: Unknown width 與 unspecified material 不被猜測

- **WHEN** source facts足以建立Waler但沒有唯一可靠width或material evidence
- **THEN** staged Waler SHALL保留明確的unknown width state與unspecified material
- **AND** 系統 MUST依既有validation呈現後續問題，不得從人工line推測width或material

#### Scenario: 失敗不消耗 member ID

- **WHEN** staged source-create配置一個新`W<n>`後，plan、rebuild或commit失敗
- **THEN** live result與其ID集合 MUST完全不變
- **AND** 下一個有效transaction SHALL依當時current IDs重新配置，不得受失敗plan影響

#### Scenario: 新 Waler 發現原本未連接的 Strut

- **WHEN** baseline Strut原本沒有Waler connection，但其terminal依新formal line與current elevation facts形成有效contact
- **THEN** affected discovery SHALL納入該Strut並重算terminal topology、端點與connection
- **AND** MUST NOT因它沒有舊`from_waler/to_waler`而跳過

#### Scenario: 新 Waler 使關係由 unique 變 ambiguous

- **WHEN** 新formal line使既有Strut或Brace terminal同時符合多個Waler contacts
- **THEN** 系統 SHALL以current topology產生ambiguity outcome與diagnostic
- **AND** MUST NOT保留舊unique connection或任選一支Waler

#### Scenario: 新 Waler 重算 Brace baseline

- **WHEN** 新formal line影響Brace terminal evidence或formal axis
- **THEN** 系統 SHALL重新建立current Brace verdict、connection與baseline
- **AND** 缺少唯一完整verdict MUST視為integrity failure，不得部分提交

#### Scenario: 新 Waler 沒有形成任何合法連接

- **WHEN** source-create與formalization完整成功，但current members均無合法contact
- **THEN** 新manual Waler MAY提交，且目前unconnected等既有validation問題 SHALL成為current Review blockers
- **AND** `can_import` SHALL依這些blockers保持false

#### Scenario: 新線完整重建並取代舊錯誤

- **WHEN** unresolved source 的人工 Waler commit 完成 staged rebuild
- **THEN** 新 live Review SHALL 只包含依新線與目前 facts 重新計算的 topology、relations、diagnostics 與 ReviewItems
- **AND** 只適用於舊辨識線或舊 provisional 狀態的錯誤 MUST NOT 保留

#### Scenario: Diagnostic 只能由完整 current assessment 取代

- **WHEN** affected member的current assessment、producer identity或verdict不完整或不唯一
- **THEN** 系統 MUST將此次rebuild視為integrity failure並保留操作前diagnostics
- **AND** MUST NOT僅因diagnostic code或source handles相似就刪除舊問題

#### Scenario: 新的合法錯誤隨修補結果提交

- **WHEN** staged rebuild 已完整且一致，但新線仍造成目前有效的未連接、重疊、端點歧義或關聯 blocker
- **THEN** 系統 SHALL 提交新的 manual formal Waler 與這些新的 ReviewItems
- **AND** `can_import` SHALL 為 false，直到使用者完成後續修補

#### Scenario: 重建完整性失敗時完整回滾

- **WHEN** staged rebuild 發生例外、缺少必要產物、結果不一致或提交前 guard 失敗
- **THEN** 系統 MUST 拒絕整次修改並保留操作前 member、source、manual decision、confirmations、diagnostics 與 downstream state
- **AND** MUST NOT 留下一支半完成 Waler 或部分新關係

#### Scenario: Existing split-member repair 保持原行為

- **WHEN** 使用者選取一支既有split child／leaf並依原member-based入口正式化
- **THEN** 系統 SHALL沿用其exact split subject、member identity與既有rebuild contract
- **AND** root source-create eligibility MUST NOT改寫、合併或取消該member repair

### Requirement: 人工採用線成為唯一正式幾何 truth

人工正式化成功後，選定有限線本身 SHALL 成為該 Waler 唯一正式 engineering line 與 contact face，`contact_face_state` SHALL 為 `formal`，且使用者可辨識其來源為候選點人工採用或 CAD 人工採用。只要該線通過既有 validation，就不要求它與 source envelope 任一外側邊共線或重合。系統 MUST NOT 同時把原 provisional axis、未選 envelope interpretation 或其他 boundary line 保留為第二條正式接觸線，亦 MUST NOT 再由 support side選擇另一條 outer face。

人工正式線的 authority 只屬於 exact Waler source identity；它 MUST NOT 建立、合併、刪除或改派其他 Waler source identity，也 MUST NOT 將一個 source 自動拆成多支 Waler。人工正式化不是自動 envelope recognition 的新 fallback，亦不得回寫或修改 original DXF。

#### Scenario: 成功提交候選點人工線

- **WHEN** 候選點正式化 decision 通過提交前重驗並成功提交
- **THEN** 目標 Waler SHALL 使用選定起終點作為唯一 formal engineering／contact line
- **AND** Preview、Review engineering data 與完成匯入後的 Waler row SHALL 使用同一條線

#### Scenario: 成功提交 CAD 人工線

- **WHEN** CAD 工程線正式化 decision 通過提交前重驗並成功提交
- **THEN** 目標 Waler SHALL 使用該 CAD 線作為唯一 formal engineering／contact line
- **AND** MUST NOT 另外從 source envelope 選出第二條正式線

#### Scenario: 合法人工線不在 envelope 外側邊

- **WHEN** 使用者採用的有限線通過既有 validation，但不與任何 source envelope 外側邊共線或重合
- **THEN** 該線 SHALL 仍成為 Waler 的唯一 formal contact face
- **AND** 系統 MUST NOT 因它不是 outer boundary而拒絕、平移或替換該線

#### Scenario: 不拆分同一來源

- **WHEN** 一個 source scope 同時支持多個完整 Waler envelope interpretations，使用者只人工採用其中一條計算線
- **THEN** 系統 SHALL 正式化目前單一 Waler member
- **AND** MUST NOT 因此建立其他 Project Waler 或宣稱其餘 source geometry 已成為另一支正式構件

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

### Requirement: 寬度與材料不得由人工線猜測

人工工程線只決定 Waler 的正式有限線，不提供新的實體 envelope 或寬度證據。`source_width_state` MUST 只使用已完成正交 supporting-line量測後的 `WalerEnvelopeFacts.source_width` 結果判斷：沒有可靠量測為 `unknown`、全部可靠量測在既有數值語意下等價為 `unique`、存在不等價可靠量測為 `ambiguous`。若為 `unique`，系統 SHALL 保留該 `source_width` 及依既有唯一匹配規則成立的自動材料規格；若為 `unknown`或`ambiguous`，系統 MUST 將 `source_width` 維持或重設為 unknown，並清除依該不唯一寬度形成的自動材料結果；MUST NOT 從人工線長度、方向、鄰近幾何、有限線段端點距離或任一 envelope winner重新量測／猜測寬度。

使用者已明確指定且仍為合法選項的 manual material SHALL 依既有人工材料 contract 保留；本 capability MUST NOT 自動替使用者選擇材料規格。

#### Scenario: 多個 interpretations 具有相同可靠寬度

- **WHEN** envelope interpretations 雖不唯一，但所有可靠代表寬度在既有幾何／材料比對語意下數值等價
- **THEN** 人工正式化後 SHALL 保留該唯一代表寬度
- **AND** 既有自動材料唯一匹配結果可依原規則保留

#### Scenario: Envelope interpretations 寬度不一致

- **WHEN** 同一 provisional Waler 的可靠 interpretations 提供不等價代表寬度
- **THEN** 人工正式化 MUST NOT 任選其中一個寬度
- **AND** 系統 SHALL 使用 unknown width semantics、清除不再可靠的自動材料結果並要求使用者另行處理材料

#### Scenario: 已有人工材料規格

- **WHEN** 目標 Waler 已有使用者明確指定且目前仍合法的材料規格
- **THEN** 人工工程線正式化 SHALL 保留該 manual material decision
- **AND** MUST NOT 以 source width ambiguity 覆寫使用者決定

### Requirement: 人工裁決必須可安全保存與重驗

已採用人工正式線 SHALL 與 Waler role、exact source identity、採用 WCS 起終點、輸入來源類型及明確正式化意圖綁定，並沿用既有 Review manual decision、confirmation invalidation、Pause／Resume 與 source exclusion／restore contract。系統 MUST NOT 只因 `selection_source` 是一般人工候選點或 CAD line，就把沒有正式化意圖的舊資料推定為人工正式 Waler。

Same-fingerprint Pause／Resume 或同一 Review 內 restore exact source 時，系統 SHALL 重新驗證 decision；只有 exact subject 唯一存在、採用線仍合法且 replay 後 downstream rebuild 成功時才恢復 formal 效果。來源被排除時 decision MUST 不影響 active engineering state；合法 restore 後可依相同重驗規則恢復。任一必要 evidence 無法重建時，系統 SHALL 保留可處理 subject、將 decision 標示為需要重新檢查，並不得套用舊 formal 效果。

#### Scenario: Same-fingerprint Resume 成功重播

- **WHEN** paused Review 以相同 fingerprint 恢復，且 exact Waler subject 與採用線均通過目前 validation
- **THEN** 系統 SHALL 恢復該人工 formal line 及其 provenance
- **AND** downstream results SHALL 從目前 canonical result 重新建立

#### Scenario: 排除後不套用人工正式線

- **WHEN** 具有人工正式化 decision 的 Waler source 被排除
- **THEN** 該 decision MUST 不影響 active Waler、connections 或 Project rows
- **AND** 原 decision SHALL 依既有 exclusion lifecycle 保留為可安全 restore 的人工 state

#### Scenario: Restore exact source 後重新生效

- **WHEN** 同一 Review 內 exact Waler source 被還原，且人工 decision 重驗成功
- **THEN** 系統 SHALL 恢復人工 formal line並重建其 downstream result
- **AND** MUST NOT 沿用排除期間的 stale connections 或 diagnostics

#### Scenario: 舊一般人工端點不得被推定為正式化

- **WHEN** 系統載入只保存一般 Waler candidate-point／CAD geometry selection、但沒有明確正式化意圖的舊 Review state
- **THEN** 系統 MUST 保持其既有相容行為
- **AND** MUST NOT 自動清除 envelope／contact-face blocker 或把 provisional Waler 升級為 formal

### Requirement: Y29 W14 可由人工選線完成幾何修補

Y29 W14 source `58D` 具有同一來源支持多個完整 Waler interpretations 的 blocking envelope ambiguity。當使用者對 W14 以候選點或 CAD 工程線明確採用一條合法計算線時，系統 SHALL 將該線正式化、移除 `58D` 上已被人工 authority 取代的 envelope／contact-face blocker，並依目前全案 facts 重建相關連接與其他 diagnostics。

W14 的人工正式化 MUST NOT 自動把 `58D` 拆成垂直與斜向兩支 Waler，也不得清除 Y29 中與 W14 無關的 Waler overlap、terminal identity 或其他來源問題。採用的 W14線只需通過既有 validation，不必落在 `58D` 任一 envelope外側邊；採用前必須顯示接觸面提示。只有當整份 Y29 Review 的所有其餘 blocking problems 亦已合法處理時，`can_import` 才可為 true。

#### Scenario: W14 採用目前顯示的暫定線

- **WHEN** 使用者選擇 W14 目前 provisional line 的起終點並明確執行正式採用，且 validation 成功
- **THEN** W14 SHALL 以該線成為 formal Waler
- **AND** Preview與確認 SHALL 提示「此線將作為圍令接觸面（支撐頂到的面），不是圍令中心線」
- **AND** source `58D` 的 `WALER_ENVELOPE_AMBIGUOUS` SHALL 不再單獨阻止匯入

#### Scenario: W14 改由 CAD 指定線

- **WHEN** 使用者為 W14 提供另一條合法 CAD 工程線並明確執行正式採用
- **THEN** W14 SHALL 以 CAD 線本身成為 formal contact face，即使該線不在 `58D` 的 envelope外側邊
- **AND** 系統 SHALL 使用與候選點採用相同的診斷範圍、重建與 lifecycle contract

#### Scenario: Y29 其他 blockers 仍存在

- **WHEN** W14 已人工 formal，但 Y29 仍有 W17／W20 overlap competition、B15 或其他 terminal identity ambiguity
- **THEN** 對應 diagnostics 與 `can_import == false` SHALL 維持
- **AND** 系統 MUST NOT 把 W14 的人工裁決解讀成全案確認
