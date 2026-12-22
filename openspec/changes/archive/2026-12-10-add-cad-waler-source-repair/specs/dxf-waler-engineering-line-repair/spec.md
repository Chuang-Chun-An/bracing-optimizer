# Spec Delta

## 閱讀導航

- **P0／必讀**：「人工修補必須是明確且合格的操作」與「未解決來源採用 CAD 線後建立一支 Waler」；兩者共同定義入口、subject occupancy、request binding、一來源一構件及提交邊界。
- **P1／條件式閱讀**：實作 CAD bridge 時閱讀 request／generation／restart scenarios；實作 source resolver 時閱讀 split／hidden／orphan scenarios；實作重建與診斷時閱讀新鄰接與合法阻擋 scenarios。
- **P2／可先跳過**：既有候選點正式化、Y29 W14 與 Preview 一般選點 scenarios 未改變核心語意；只有修改既有 member 路徑時才需逐項對照。

## MODIFIED Requirements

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

## ADDED Requirements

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
