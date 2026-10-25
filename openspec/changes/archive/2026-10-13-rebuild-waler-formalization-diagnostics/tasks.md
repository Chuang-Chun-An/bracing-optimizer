# Tasks

## 實作前閱讀

- **Task Group 1**：先讀`proposal.md`「已決策事項與Apply安全閘門」、`design.md`「白箱確認／TD-1已決策：A2」及spec「Structured terminal topology不得沿用舊provisional facts」。先鎖定automatic baseline、Manual Review canonical-line adapter、Brace contact projection與unique-first normal契約；不再比較或重選A／B。
- **Task Group 2**：先讀`design.md` Decision 1與3，以及spec Requirement「只解除被人工裁決取代的問題」全部scenarios；特別區分Waler-role與member-role的同code producer。
- **Task Group 3**：先讀`design.md` Decision 2與「TD-1已決策：A2」，以及spec Requirement「正式化後必須原子重建下游結果」的structured topology／current diagnostic scenarios。
- **Task Group 4**：先讀`design.md` Decision 4與6，以及spec的合法Review blocker／mutation integrity failure scenarios。
- **Task Group 5**：先讀`design.md` Decision 5、base repair spec「人工裁決必須可安全保存與重驗」及paused recovery spec「人工圍令正式化 decision不得跨內容靜默轉移」。
- **Task Group 6**：回讀proposal In／Out of Scope、delta spec兩個完整Requirements與相鄰`enrich-dxf-review-diagnostic-details`的identity invariant，確認沒有擴張到display、automatic recognition、persistence或Solver。

## 1. 鎖定A2抽取前提與automatic等價baseline

- [x] 1.1 在`tests/test_dxf_waler_engineering_line_repair.py`與contact-face focused tests加入characterization，證明目前`apply_candidate_point_selection()`會重算`from_waler`／`to_waler`但不更新`terminal_topology_authoritative`／`terminal_topology`；驗證測試可穩定重現舊structured facts。（對應Design白箱確認）
- [x] 1.2 鎖定`build_member_terminal_evidence()`抽取前的automatic observable baseline，涵蓋evidence／issues／排序、Strut selected identity、direct ambiguity、Brace axis extension、member-role`WALER_CONTACT_FACE_UNRESOLVED`及輸入順序determinism。（驗證：characterization fixtures逐筆保存預期輸出，不修改production behavior）
- [x] 1.3 建立A2 Manual Review adapter的contract fixtures：target使用人工有限line、其他active Walers使用staged `world_start/world_end` canonical lines；鎖定受影響member集合與不相關topology byte-for-byte保留，且不得解析label或從`line_candidates`猜回envelope。（驗證：finite intersection、competition及unrelated stability預期輸入／輸出均可重現；若無法成立則停止並回報Spec／code衝突）
- [x] 1.4 Characterize `build_brace_terminal_verdicts()`對contact resolution的最小依賴，並建立identity＋finite contact line projection fixtures，涵蓋manual target、其他formal Waler、provisional Waler缺席、兩端交點及非法有限線。（驗證：不需偽造`side_sign`即可完整表示Brace verdict輸入）
- [x] 1.5 建立manual support-normal fixtures，證明現有`support_side_normal()`不等同unique-first evidence contract，並鎖定unique優先、只有competing、兩側衝突、無可靠evidence與degenerate direction結果。（驗證：預期normal／`None`與base contact-face spec一致）

## 2. 鎖定四code producer／cause與legacy disposition

- [x] 2.1 在`tests/test_dxf_waler_engineering_line_repair.py`建立四種Waler-roleautomatic outcomes及帶related Strut／Brace handles的composite messages，驗證現行exact tuple filter會使composite contact message殘留。（驗證：change前failing acceptance穩定重現；對應四code cause scenario）
- [x] 2.2 加入member-role`WALER_CONTACT_FACE_UNRESOLVED`cases，分別覆蓋零長度member軸與selected identity無合法交點，鎖定它們不可因同code被Waler formalization清除。（驗證：member-role同code scenario通過）
- [x] 2.3 在`dxf_import/waler_engineering_line_repair.py`實作bounded disposition：同時驗證allowlisted code、`role == "waler"`、唯一active Waler exact subject、target相等及可證實producer cause；零／多subject、不同target、member role及非allowlisted code一律不清除。（驗證：exact、composite、subset、多Waler、empty identity與unrelated tests通過；對應Design D3）
- [x] 2.4 鎖定存活message的`severity`、`code`、`role`、文字、`source_handles`與`member_ids`完全不變，且不得解析message字串或以單一handle intersection判斷subject。（驗證：before／after identity tuple與相鄰display tests通過）

## 3. 實作人工正式線的current-state structured rebuild

- [x] 3.1 在`dxf_import/waler_contact_face.py`抽出A2中性pure terminal relation core，集中既有candidate資格、tolerances、selected identity、direct relation、unique／competing判斷與Brace axis-extension規則；core不得依賴UI、mutable Importer或contact-face selection。（驗證：Task 1.2 baseline全部通過）
- [x] 3.2 建立automatic adapter，將既有`WalerEnvelopeFacts`／provisional facts轉為中性input，並讓recognition沿用core輸出後才執行既有`resolve_waler_contact_faces()`。（驗證：抽取前後evidence、issues、排序、contact outcome與既有automatic tests完全等價）
- [x] 3.3 建立Manual Review adapter，以exact target人工有限contact line與其他active Walers目前canonical lines評估受影響members；不得反建envelope、呼叫automatic outer-face selection、改寫不相關topology或替competing identity選winner。（驗證：Task 1.3、finite intersection、ambiguity、Brace extension與unrelated stability tests通過）
- [x] 3.4 抽出Brace verdict所需的canonical contact-line projection／pure core：automatic path由既有resolutions投影，manual path由target人工線及其他formal Waler canonical lines投影，provisional Waler不提供formal entry。（驗證：Task 1.4及既有Brace verdict tests通過，manual path不建立虛假`side_sign`）
- [x] 3.5 抽取或重用既有side分類primitive建立pure unique-first support-normal reducer，並讓manual target的Review初始化消費該結果而非重新呼叫connection-based `support_side_normal()`。（驗證：Task 1.5與contact-adjustment focused tests通過，automatic path不變）
- [x] 3.6 將Manual Review adapter、共用core、contact projection及normal reducer接入`formalize_waler_engineering_line()`的staged path，確保受影響Strut topology、Brace verdict、幾何connections及review baseline來自同一manual line／evidence。（驗證：provisional axis與manual line不同的fixture不再保留舊topology或產生第二份normal）
- [x] 3.7 讓`candidate_points.py`既有connection／association rebuild消費或對齊A2 outcome，不得另行選擇competing Waler winner；重建connection、association、double-support與duplicate diagnostics時先移除舊producer結果再產生目前結果。（驗證：resolved、unresolved、ambiguous及unrelated fixtures通過）
- [x] 3.8 驗證`WALER_OVERLAP_COMPETITION`、`AMBIGUOUS_WALER_CONNECTION`、未連接、association、duplicate及長度問題依current facts保留／重產，且舊Waler contact blocker不被用來代表新member問題。（驗證：current diagnostic regression通過）
- [x] 3.9 參數化驗證等價`manual_candidate_points`與`cad_manual`產生等價structured topology、connections、diagnostic codes、Review eligibility及baselines，只保留既有provenance差異。（驗證：candidate／CAD focused test通過）

## 4. 區分 transaction integrity 與合法 Review blocker

- [x] 4.1 在`tests/test_dxf_review_workflow.py`覆蓋`plan_waler_engineering_line_repair()`：確認staged world／projected result、ProblemRecords、ReviewItems、confirmations與`can_import`來自同一message集合。（驗證：不出現formal Waler配stale contact blocker）
- [x] 4.2 建立合法blocker案例：structured rebuild完整但仍有terminal ambiguity、overlap competition或未連接問題；確認plan／commit成功保留manual formal line，同時`can_import == false`。（驗證：合法Review blocker scenario通過）
- [x] 4.3 建立integrity failure案例：resolver例外、不完整／不一致topology、stale revision、fingerprint變更及plan equivalence失敗；確認`world_result`、projected result、revision、confirmations、manual authority、messages與candidate store全部不變。（驗證：atomic rollback tests通過）
- [x] 4.4 驗證commit後CandidatePointStore、Workflow snapshot與Review selection同步；Dialog只使用既有snapshot refresh，不新增UI-side message hiding。（驗證：workflow與review layout tests通過）

## 5. 鎖定 manual-over-automatic authority 與lifecycle

- [x] 5.1 在source exclusion／replay tests鎖定fresh recognition先得到`formal/automatic`時，合法saved decision仍最後套用人工線並成為`formal/manual_repair`；automatic result不得重選面、否決或覆寫。（驗證：既有preserved-auto-recognizable hint與新增authority assertions通過）
- [x] 5.2 驗證support evidence同側、兩側衝突及無evidence：後兩者只使`support_normal_world`為unknown，manual contact face仍formal；後續adjustment以既有`WALER_SUPPORT_SIDE_UNKNOWN`原子阻擋。（驗證：contact adjustment focused tests通過）
- [x] 5.3 驗證same-fingerprint Resume與exact source restore使用同一formalization／topology／diagnostic path，stale provisional message不復活；非法線、subject消失及changed-content recovery仍進入needs-review／disabled且不得轉移authority。（驗證：source exclusion與recovery focused tests通過）
- [x] 5.4 在目前核准的Y29舊版fixture由fresh result建立受控stale composite前置狀態：S1 `D7`暫存對W5 `211`的舊topology／connection及兩者共同定位的Waler-role blocker；驗證W5 manual formalization後S1 topology／connection依人工線與目前facts重建、舊blocker消失，而S1對W1的連接及terminal ambiguity按current facts保留。（驗證：指定fixture regression通過）
- [x] 5.5 另鎖定fresh Y29舊版辨識仍維持W5 `211`為`formal/automatic`、S1 `D7`連到W1及既有terminal outcome，確認本change沒有修改automatic recognition。（驗證：現有與新增Y29 recognition tests通過）

> **Apply 決策（2026-10-13）**：Maintainer已核准使用repository既有的Y29舊版fixture（`Y29_DXF_PATH`）作為本change驗收基準。該版本W5 identity為`('211',)`、S1 identity為`('D7',)`，fresh S1連到W1且W5沒有相關構件；因此5.4以fresh result建立明確的受控stale S1→W5前置狀態，驗證正式化後回到current fixture truth，不把另一版本的handles relabel到本fixture。

## 6. 相容性、文件與最終驗證

- [x] 6.1 與`enrich-dxf-review-diagnostic-details`整合：formalization mutation可改變canonical message existence，但所有存活message identity欄位、formatter與90-code catalog不變。（驗證：`tests/test_dxf_review_items.py`及該change focused tests通過）
- [x] 6.2 Implementation完成後更新`docs/WORKFLOW.md`「Provisional Waler人工正式化」，將「複合handles一律保留」改為producer／cause-aware disposition＋current rebuild，並說明legal blocker與integrity failure分流；確認Architecture／Domain／Solver truth無變更而不修改其他長期文件。（驗證：文件與已實作行為一致）
- [x] 6.3 執行Waler repair、contact-face、Review workflow／layout、source exclusion／recovery、contact adjustment及Y29 focused tests，確認四code、structured topology、candidate／CAD、failure分流及manual authority scenarios全部通過。（驗證：focused suite零失敗）
- [x] 6.4 執行DXF overlap／topology、double-support、review confirmation、module boundary及完整regression；不得刪測試、降低assertion或更新錯誤golden結果規避失敗。（驗證：expanded與full suite零失敗，已知限制另行回報）
- [x] 6.5 執行`openspec validate rebuild-waler-formalization-diagnostics --strict`與`$openspec-verify-change rebuild-waler-formalization-diagnostics`，逐項對照proposal、A2 automatic等價證據、兩個MODIFIED Requirements、Design Decisions及實際diff；A2 contract未滿足或有scope外修改時不得建議sync／archive。（驗證：strict validation與implementation verification通過）
