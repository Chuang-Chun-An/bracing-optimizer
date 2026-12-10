# Tasks

## 實作前閱讀

- **Group 1**：讀 `proposal.md` 的「不變事項」、`design.md` D1／D2／D4 與「Source subject 狀態表／Baseline facts 矩陣」；讀 repair spec 的目標資格、request、split／hidden／orphan scenarios。
- **Group 2**：讀 `design.md` D3／D5／D8；讀 repair spec 的 staged create、ID rollback、affected discovery、blocker／integrity scenarios。
- **Group 3（Stop Gate A）**：回讀 repair spec 所有 source-create scenarios；Gate 通過前可先跳過 Dialog／UI 實作。
- **Group 4**：讀 `design.md` 的 Affected-member 調查與 mutation／blocker 表；只在既有 producer 測試失敗時回讀 main spec 的完整診斷 Requirements。
- **Group 5**：讀 `design.md` D7／Persistence proof 與 `paused-dxf-review-source-relink` modified Requirement。
- **Group 6（Stop Gate B）**：核對完整 create→save→hydrate→replay 鏈；Gate 通過前不得接 UI。
- **Group 7**：讀 `design.md` D2／D6、repair spec 的 CAD request lifecycle scenarios與既有 `test_cad_builder_integration.py` contract。
- **Group 8**：回讀 proposal Impact、兩份delta specs全scenarios、design Risks／Backward Compatibility，再做回歸與OpenSpec verification。

## 1. Target、subject occupancy、baseline 與 CAD protocol contract

- [x] 1.1 在 `dxf_import` 新增不可變的 source-bound Waler target descriptor，包含 normalized exact source、optional member／split subject、base revision、fingerprint與occupancy signature；以單元測試驗證member target、pristine root、錯誤role、空來源及stale snapshot。
- [x] 1.2 實作pure subject occupancy resolver，完整檢查visible members、split roots／operations／node inputs／active／hidden subjects、source catalogue、pending／invalid manual overrides、exclusion、recovery／quarantine、double-Waler及elevation ownership；以表驅動測試覆蓋design狀態表每一列並驗證具體拒絕理由。
- [x] 1.3 定義baseline descriptor與source-kind completeness matrix，列出role、handles、layer、entity types、geometry／provenance、elevation owner、width state與material evidence；以測試證明完整loose-LINE來源可建立，而缺transform／path／Z／order或互相矛盾facts的來源被拒絕且不產生member。
- [x] 1.4 從saved loose-Waler replay抽出共用staged member factory與ID allocator，讓interactive create與replay共用baseline fields；以測試驗證smallest-free `W<n>`、unknown width、unspecified material、pristine root only與失敗不消耗live ID。
- [x] 1.5 在CAD infrastructure定義向後相容的request／event envelope parser與validator，涵蓋`protocol_version`、purpose、session nonce、request ID、generation、expected role及event ID；以unit tests驗證legacy main events仍可讀、repair event缺欄位／錯role／舊generation被拒絕。
- [x] 1.6 保留既有member-based exact source + split subject resolver；以regression tests證明provisional、manual formal與split child／leaf repair eligibility未被root source resolver改寫。

## 2. Staged source-create／update 與原子 Workflow transaction

- [x] 2.1 擴充pure Waler repair operation，使pristine unresolved root可由validated baseline descriptor在staged result建立一支Waler後共用formalization；以測試驗證零競合subject建立一支、既有member路徑更新原ID、任何hidden／split／orphan／manual／requires-review／double subject拒絕。
- [x] 2.2 讓create與update共用engineering/contact-line hard validation、manual authority、candidate endpoint provenance及width／material policy；以測試驗證合法line成為唯一formal contact line，且人工line不建立source、width、material、elevation或split authority。
- [x] 2.3 擴充`DXFReviewWorkflow` repair plan，接受source target與adopted CAD pair identity並保存完整staged world/result/problem records/ReviewItems/confirmations；以workflow tests驗證plan不改live member、candidate store、ID集合、authority、diagnostics、confirmations或revision。
- [x] 2.4 擴充commit guard，重驗request adoption、revision、fingerprint、exact source、occupancy signature、excluded state、baseline descriptor、elevation owner、member cardinality與staged equality；以race tests驗證plan後新增split child／hidden parent／manual subject、restore或source change都判stale並完整回滾。
- [x] 2.5 完成atomic adoption：只有全部guard成立才一次取代live state、重建candidate store、增加revision並計算confirmation effects；以故障注入測試驗證每個late failure均無partial Waler、已消耗ID、混合diagnostics或部分relationships。

## 3. Stop Gate A：Source-create 與完整 rebuild 證明

- [x] 3.1 建立focused fixtures覆蓋exact root零occupancy建立、唯一既有member更新、多member衝突、hidden parent、單一split leaf、orphan child、invalid manual subject、requires-review與完整cancel後重新合格；執行測試並記錄所有結果，任一未通過即停止後續UI工作。
- [x] 3.2 證明interactive create與same-fingerprint replay使用同一baseline helper及相同baseline fields；比較source identity、layer／entity types、elevation、width state、material、authority與ID allocation，差異即停止並回修core contract。
- [x] 3.3 建立新Waler接觸原本unconnected Strut、使relation unique→ambiguous、影響Brace verdict／baseline及完全無合法contact的fixtures；驗證affected discovery掃描全部baseline Strut／Brace與staged contact lines，而不是只看舊connections。
- [x] 3.4 驗證完整rebuild涵蓋terminal topology、connections、candidate points、associations、double-support eligibility、contact review、Brace baseline、diagnostics、ReviewItems與`can_import`；缺任一current assessment／verdict必須是integrity failure。
- [x] 3.5 驗證current engineering blockers可隨完整新state提交：terminal ambiguity、overlap、unconnected、association或contact blocker仍顯示且`can_import == false`；不得將其誤判為mutation failure或隱藏。
- [x] 3.6 **Stop Gate A**：執行Group 1～3全部focused tests與既有member／split regression；只有source-create、rollback與rebuild證據全部通過才可進入Groups 4～7，否則停止Apply並回報差異。

## 4. Diagnostics、Review projection 與 confirmations

- [x] 4.1 讓source-created Waler沿用既有replaceable diagnostic producer scope；以測試重現修正後舊source／provisional／connection錯誤殘留案例，確認只有完整current assessment授權取代，無關或不唯一producer保留。
- [x] 4.2 對affected Strut／Brace與新Waler重建current diagnostics及ReviewItems；以測試驗證old unique→current ambiguous、old failure→current success、old failure→different current failure都顯示正確current reason。
- [x] 4.3 沿用`valid_review_confirmations`與mutation effects，讓內容與owner仍可解析者保留、initiating source與真正受影響subjects失效；以workflow tests核對invalidation清單與失敗交易零變更。
- [x] 4.4 驗證new member candidate points由formalization建立、commit後store從committed members重建，且未建立synthetic source owner；以candidate store與Preview projection tests確認member ID／point ID可解析。

## 5. Capture、serialize、hydrate、Resume 與 Relink

- [x] 5.1 驗證source-created manual Waler可由既有`SourceManualOverride` capture exact source、WCS endpoints、`cad_manual`與formalization intent；以mapping round-trip測試確認不新增欄位，project schema維持6、`review_state_version`維持2。
- [x] 5.2 讓same-fingerprint Resume與`EXACT_MATCH` replay使用Group 1共用occupancy resolver／baseline factory：pristine零member建立、唯一安全member更新、hidden／split／orphan／invalid manual／多member拒絕；以recovery tests驗證display ID與幾何相近不取代source identity。
- [x] 5.3 擴充changed-content disposition：candidate provisional或active unresolved exact source為`requires_review`，來源消失／角色改變／excluded／無法定位為`disabled`，candidate automatic formal使用candidate結果；以summary tests驗證舊line、member existence、diagnostic suppression與connections不轉移。
- [x] 5.4 加入legacy regression，驗證只有一般`manual_candidate_points`／`cad_manual` geometry selection、沒有formalization intent時，不會從unresolved source建立Waler或清除blocker。
- [x] 5.5 驗證CAD request／session／generation、UI draft、staged baseline snapshot及暫時ID不序列化；保存與重開後必須建立新request，且只有commit後manual decision可replay。

## 6. Stop Gate B：完整 persistence lifecycle proof

- [x] 6.1 建立完整fixture執行`unresolved source → CAD adoption → staged create → commit → capture override → project serialize → parse → new Workflow hydrate → same-fingerprint replay → rebuild`，比對exact source、WCS line、input source、intent、authority、baseline fields與current relationships／diagnostics／ReviewItems／confirmations／revision／`can_import`。
- [x] 6.2 對完整鏈每個階段注入失敗，驗證candidate-based／paused state保持原子，沒有partial Waler、已消耗ID、部分connections、舊diagnostic suppression或confirmation變更。
- [x] 6.3 驗證`EXACT_MATCH`與same-fingerprint對pristine root產生相同結果，changed-content只產生`requires_review`／`disabled`且不replay authority。
- [x] 6.4 **Stop Gate B**：執行Group 5～6全部serialization／project save-load／recovery tests；只有完整round-trip與failure atomicity均通過才可接Group 7 UI，若發現需要新durable field或schema migration則停止Apply並回Planning Review。

## 7. 共同 CAD 入口、LSP handshake 與明確採用 UI

- [x] 7.1 修改`cad_builder.lsp`加入固定格式repair request lease讀取，並在ADDWALER event回寫purpose、session nonce、request ID、generation與expected role；以integration tests驗證一般ADD／UPDATE／CANCEL相容、pending one-slot保護與tagged stale event精確consume／reject。
- [x] 7.2 修改`dxf_import/dialog.py`的共同入口：active pristine unresolved source與既有repair-eligible member使用相同按鈕，不顯示create／replace；以layout／interaction tests驗證excluded、hidden、split、orphan及不完整baseline顯示具體不可用理由。
- [x] 7.3 啟動入口時建立source-bound request並保存短生命target map；接收event時驗證purpose、session、request、generation、role、revision、fingerprint與occupancy；以tests覆蓋Source A→選Source B、APP restart、N→N+1、錯role、main update、cancel及untagged event。
- [x] 7.4 unresolved source只保存WCS CAD draft並提供既有正式化確認與接觸面說明；以UI tests驗證讀線不建立member，明確採用才呼叫plan／commit，selection改變、關閉或取消會撤銷request／draft且live state不變。
- [x] 7.5 維持既有member的`CandidatePointStore` CAD pair路徑，並以request adoption snapshot防止工具開啟後pair被替換；以regression tests驗證舊工具拒絕、重新開啟後可採用最新pair。
- [x] 7.6 對excluded source提示先「復原此來源」；以source-exclusion tests驗證restore只恢復source、撤銷舊request／draft、重新計算occupancy，且必須重新指定後才可修補。

## 8. 文件、回歸與 OpenSpec verification

- [x] 8.1 功能與測試通過後更新`docs/WORKFLOW.md`的Waler人工正式化流程，加入request handshake、pristine unresolved root、先復原、staged commit、合法blocker與replay lifecycle；確認Architecture／Domain／Solver truth未改變而不修改其他長期文件。
- [x] 8.2 執行最接近修改的Waler repair、Review workflow／layout、CAD bridge、source exclusion、split lifecycle、elevation與recovery tests，確認全部通過且沒有刪除測試或降低assertions。
- [x] 8.3 依實際受影響模組擴大DXF import／architecture boundary regression，確認既有split、double-Waler、CornerBrace、double support、column association、save/load與`can_import`無回歸。
- [x] 8.4 執行`openspec validate add-cad-waler-source-repair --strict`與`openspec verify`／專案既有change verification，逐一對照兩份spec scenarios、Stop Gate證據與實作；全部完成前不得archive或sync。
