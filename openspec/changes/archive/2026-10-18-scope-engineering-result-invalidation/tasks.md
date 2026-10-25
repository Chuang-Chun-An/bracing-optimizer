# 工程資訊修改失效與確認：實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：proposal「快速摘要」「逐支選取與整體評估」「範圍」；本文件「實作前閱讀」；開始組別的直接對應 task。無須先讀所有現有 specs。
- **P1 實作前閱讀**：依下表閱讀 design Decisions 與 Requirements，然後按 1 → 2 → 3 → 4 → 5 → 6 → 7 的 dependency order 實作。
- **P2 需要時再讀**：design D8／D9 的現況證據、R1～R3／待確認清單與 regression 模組；同高程連接、CAD／DXF policy 改版及 Solver tuning 可先跳過。

## 實作前閱讀

以下保留原規劃的實作順序與驗證條件；實際完成狀態見各項勾選及末尾「實作驗證紀錄」。活躍工作樹中其他 change 的未完成實作不納入本 change。

| Task group | Proposal／Design | 直接對應規格 |
| --- | --- | --- |
| 1 相依 facts | proposal 範圍；design D1／D2 | impact「依修改前後的有效相依輸入決定影響」「雙路支撐依共同布局單位處理」 |
| 2 成果狀態 | proposal 逐支與整體／來源補正；D2／D4／D7 | lifecycle「單支布局與整體判定分開」「缺失支撐不使其餘布局消失」「支撐布局來源須逐支記錄且不得猜測」；global delta 前兩條 |
| 3 Runtime | D6 保守 trigger／D9 U3 | lifecycle「有成果 effects 才使全部 Solver snapshot 失效」「兩類 runtime 快取只在接受成果 effects 後清空」「工程編輯與 Solver snapshot 建立須沿既有模態邊界序列化」；global delta 晚到結果 requirement |
| 4 保存時間 | D4 逐支來源／D7 | schema delta 全部，含來源 map；lifecycle「修改與保存不偽造計算時間」 |
| 5 修改交易 | proposal A＋A1／不變事項；D3 ID／成果／連接／高程同步及 D9 | impact「先驗證完整修改並識別無變更」「有成果變更時先顯示實際影響」「取消與未接受的修改保留正式狀態」「確認須提交仍有效的同一份影響計畫」「構件重新命名須原子轉移成果與全部已確認引用」 |
| 6 使用與人工編輯 | proposal 不變事項；D5 | lifecycle「所有畫面及輸出使用同一成果狀態」；support editor delta 全部 |
| 7 綜合驗證 | proposal scope／重評條件；D8／Risks | 本 change 各 scenario；既有 transaction、Jack、adjacency、人工 no-op、CAD cancellation contracts |

規格簡稱：impact = `specs/engineering-input-change-impact/spec.md`；lifecycle = `specs/partial-result-lifecycle/spec.md`；其餘 delta 以各自 capability 名稱識別。下列每項中的驗證為該 task 的完成條件，不可只新增 helper 而未驗 observable behavior。

## 1. 工程相依 facts 與影響計畫

- [x] 1.1 在 Application 新增小型工程修改 request／impact plan／outcome contracts，沿用 ProjectDataModel／ProjectResultModel ownership；依 D1 把 layout／assessment／search facts 分開。驗證：新增 focused `test_engineering_input_change_impact`，證明 planning 不改原 model、cache 或 result（impact 前兩條）。
- [x] 1.2 重用／小幅抽出 solver_input_builder 的 scoped 純轉換，使 unrelated invalid row／shared group 不阻斷有效 facts 的比較，不改既有 builder 對 solver 的驗證語意。驗證：同案含 unrelated invalid geometry／group，影響仍限可識別 dependency closure；現有 `test_solver_input_builder` 通過（D1 unknown 分支）。
- [x] 1.3 依 D9 R1～R3 清單在 Application 準備三類 ID 的 A＋A1 原子轉移，Waler 連動 Strut／Brace FromWaler／ToWaler；純改名先按同構件對齊，不當 layout／連接／參與集合變更。驗證：逐項查 result key、visibility、origins、provenance、lifecycle 三清單、高程及已確認證據引用；S1→S1A 保留人工布局與 Z1 狀態，W1→W1A 保留 Waler／S1／S2 成果且列 S1／S2／B1 引用改寫，衝突整次拒絕。同次其他欄位仍按 D1；依已決 U1 保留歷史文字／無 member 引用的擴充原值，無法排除正式引用的未知位置於 staging 整次拒絕並列明，無確認／runtime 副作用。新 provenance 按 D4 明確 list／map 引用轉移，runtime 按 D6 序列化，不猜測未知 mapping（impact 改名 requirement）。
- [x] 1.4 實作 Strut 欄位矩陣：nominal 長度、world geometry、Column／Beam effective stations、四個 brace offsets、端型、material context、JackCount、targets、RequiredJoints／slot、Associated IDs。驗證：四 offsets 只影響 Waler、純 target 不判人工 invalid、raw 改而 effective stations 相同仍保留、side-only 影響正確（impact／lifecycle 第一條）。
- [x] 1.5 實作 old/new SharedLayoutGroup closure 與精確共同契約比較，重用 merged piles／required contexts。驗證：單 lane 柱位／必要斷點／端型變動清完整受影響共同單位，無關同區布局保留，不產半組（impact「雙路…」）。

## 2. 逐支保留與整體適用狀態

- [x] 2.1 在 ProjectResultModel 定義 typed lifecycle／coverage／assessment view 及選用 version 1 metadata，明確區分 preserved／invalidated 與舊檔 absent；不改 Algorithms scoring contract。驗證：未改 plan 的 pieces／score／verdict 完全相同，整體失效不是個別 invalid（lifecycle「單支布局…」）。
- [x] 2.2 依 impact plan 精確移除工程輸入受影響的 Waler 方案與 Support physical plans（純改名走 A＋A1，全部保留轉移），清理相應 visibility／空容器。驗證：同案混合 Single／Global／manual／hidden 多方案，確認清除清單與結果一致，無關項目深層值保留（impact、global delta「部分輸入…」）。
- [x] 2.3 實作 Zoning 改派的保留布局搬移及不與使用者名稱碰撞的未分區 retained container；不改 pieces／input stations，不覆寫目標區其他方案。驗證：Z1→已有完整結果的Z2→空白，前後歸屬、visibility、人工來源與缺失清單正確；Z2加入S1後 engineering／optimization不再適用，不保留舊完整合法宣稱（lifecycle「缺失支撐…」）。
- [x] 2.4 更新受影響 Zoning 的 engineering／optimization applicability；保留原完整 aggregate／comparison／unknown raw diagnostics 作歷史，current view 不復用。驗證：S1／S2／S3 清 S2 不把 S1／S3接成相鄰，不顯示舊 minimum／總分為目前值，target-only 只撤搜尋結論（D4）。
- [x] 2.5 新 Global adoption 建立 D4 version 1 的 lifecycle.global_selection_provenance（selection_id、participant_ids、明確 input_signature），同 selection 各副本一致；工程修改只撤相關 selection 整體判定，舊缺省依歷史 cohort處理。驗證：W1清除而 W2原選定方案、局部 score及visibility留下，沒有DP／GA呼叫、沒有自動切rank1；W1純改名同步全部 participant_ids／waler_facts keys，保留selection_id／順序／facts／applicability，副本矛盾或目標key衝突整次拒絕（global delta 前兩條及來源 version requirement）。
- [x] 2.6 在 Application result.lifecycle 建立逐支 support_plan_origins（automatic／manual／unknown）與唯讀投影；新 Support 結果成功採用才標實際採用者 automatic，保留／搬移／清除布局時同步保留／轉移／移除來源，舊缺省投影 unknown。驗證：相容 cache 命中採用、失敗／stale不更新、部分分區來源混合、Zoning 搬移、後續自動替換人工均符合 lifecycle「支撐布局來源須逐支記錄且不得猜測」，不改 Algorithms 或來源缺省的正式資料。

## 3. 保守全取消與 runtime cache 清空

- [x] 3.1 僅在有效工程修改已接受且有 committed 方案清除／applicability失效 effects 時，沿 invalidate_open_and_running 的全失效語意讓全部 open snapshots stale、取消全部 running executions，並清空 Support Phase1 cache／Waler memory；必要時最小拆開 registry 資格屏障與通知，使 prepared Project state 在通知前完成 plain-reference commit，保留原全取消 wrapper 的 CAD 行為，不新增 scoped registry、部分cache保留或cache key升級。驗證：直接登記多種handles時有無相依都全失效，兩類cache全空；completion先到／edit先到、stage failure及listener例外不產生部分交易或恢復舊資格（D3／D6、lifecycle保守runtime兩條）。
- [x] 3.2 驗證現有 stale completion／progress／cache adoption guard，不讓取消後的worker補回result、diagnostics、時間、dirty或兩類cache。負例覆蓋 Remark、純改名、no-op、取消、invalid及其他沒有成果effects的修改：不取消Solver、不撤銷資格、不清cache、不彈清除確認。依 D6 驗證三入口先完成編輯才build／register、重複FocusOut為no-op、模態期間另一筆無成果effects的ID／輸入修改於驗證邊界拒絕。cache驗證純改名原key／value不變；新ID含ID key無alias命中、普通Support沿既有clone使用目前ID、必要接點沿既有refresh，不改cache key。現有running close仍不取消worker。

## 4. 保存、重開及計算時間

- [x] 4.1 明確serialize／hydrate lifecycle、scope kind與D4 version 1 selection provenance，不依dynamic attributes；新增選用metadata格式驗證，維持schema4／row contract。驗證：version／型別／references／coverage矛盾整筆Open拒絕、原state保留，provenance UUID／participant唯一性／signature key集合及同selection副本完整驗證，失效歷史participant可已不在input；無metadata檔原樣讀取且不補造來源（schema第一條及全域來源version requirement）。
- [x] 4.2 保持support_result_contract對retained plan的piles／placements／issues／RequiredJoints slot與完整shared驗證，不以partial metadata放寬。驗證：普通partial含完整G1可往返、半組／stale piles拒絕，未知raw JSON extensions與歷史comparison來源保留（schema delta第二條）。
- [x] 4.3 在工程失效transaction重建persisted projection時保留原last_calculated_time，修正缺值序列化不補now；全部成果清除時才None。驗證：修改／Save／SaveAs／Open不偽造時間，真正Solver／人工changed commit仍沿原時間政策（lifecycle最後一條）。
- [x] 4.4 加end-to-end保存fixture：部分Support、跨區／未分區retained、W1清除而W2global來源保留、隱藏人工布局及A＋A1純改名。驗證：純改名後全部已確認成果／連接／visibility／origins／provenance／lifecycle current／retained／evaluated IDs／高程對應新ID、無舊正式引用且applicability不變；save-reopen後每個layout／visibility／manual／missing／state／timestamp一致，cache／pending plan／registry沒有持久化、沒有Solver／evaluator呼叫（schema delta／D7）。
- [x] 4.5 明確 serialize／hydrate 選用逐支來源 map；存在時驗證 key 集合與 retained plans 完全一致及合法值／型別，缺省維持缺省。驗證：自動／人工／未知混合往返、Open 後 Save／Save As 不回填舊來源、缺／多來源引用與非法值整筆拒絕；沿既有 member_elevations 格式確認 rename fixture 往返不改其版本（schema「選用逐支支撐來源須往返且不補造歷史」）。

## 5. 工程資訊修改前確認與一致交易

- [x] 5.1 將 Main inline／detail、完整 Jack 及 RequiredJoints 入口改為先 staging，保留原 parsing／validation及no-op語意。驗證：錯誤／no-op不彈成果確認、不改row／cache／時間／dirty／registry，原可編輯的暫時invalid Zoning仍可編輯（impact 第一條）。
- [x] 5.2 用同一 impact plan 產生確認摘要及清除／狀態／保留清單，列出人工與隱藏方案、構件 IDs、原因；來源缺省標「來源未知，可能含人工修改」而不猜成自動或省略；有成果effects列明全取消／清兩類cache。驗證：summary數量與採用effects相符，來源 automatic／manual／unknown 與正式紀錄一致，沒有成果effects的逐格編輯（含純改名）不彈成果確認、不取消Solver／清cache，引用改寫只列非阻擋資訊（impact「有成果…」）。
- [x] 5.3 實作接受時的 scoped baseline重查、目前state rebase與effects變更重新確認，防止Enter／失焦重入。驗證：新增人工方案須重確認、無關visibility／新結果保留、同一request不重複採用；取消不回滾期間其他新state（impact最後兩條）。
- [x] 5.4 組成完整 ProjectStateMutationOutcome：資料／結果／metadata／cache／DXF binding／dirty一次commit，所有copy／summary／serialization錯誤於commit前結束。驗證：各stage注入失敗皆保留舊state；commit後refresh失敗保留一致新state並進projection_stale（impact「確認須…」及既有transaction spec）。
- [x] 5.5 整合 active cell／detail／高程 edit與Save／navigation及三個Main Solver入口的共用preflight：先完成原應提交編輯及確認，成功後才validate／build／register；取消／invalid／pending／重入終止開啟，不靜默套用Jack／RequiredJoints完整草稿，保留原模態操作。驗證：`test_main_project_editing`、`test_project_navigation_guard`涵蓋dirty原已true、Save或開Solver觸發確認取消、Esc／關閉與成功一次採用；改名／長度編輯後立即開三種Solver只建立新輸入、無成果也相同，排入的重複FocusOut不重提、晚到另一筆修改拒絕且無state副作用（D3／D6、lifecycle入口序列化）。
- [x] 5.6 將 WalerID／StrutID／BraceID、D9所有已確認成果／visibility／support_plan_origins／D4 version 1 selection provenance／lifecycle current／retained／evaluated IDs及高程在同一staged交易轉移；Waler A1同步全部Strut／Brace端點引用，摘要列改寫清單，不視為連接改變。驗證：三表有／無高程、S1人工方案改名及Z1狀態不變、W1→W1A保留Waler與S1／S2成果並同步B1、目標成果／引用／高程衝突整次拒絕，取消／stale／stage failure全部不轉移；Save／Open舊正式ID不殘留，純改名無清除確認／無Solver取消／無cache清空。已決U1負例驗證未知正式引用整次拒絕且state全不變；正例驗證歷史文字含舊ID仍原樣Save／Open，無引用擴充保留、不新增一般Open拒絕條件。provenance全部副本同步、runtime cache原key原值不轉移；其他同次欄位照D1效果處理（impact改名requirement、schema rename往返scenario）。

## 6. 部分成果的人工修改及各使用路徑

- [x] 6.1 擴充 Support Editor 的必要工程context baseline及partial branch，目標／完整shared以現有evaluator評估，不以縮短plans跑完整assembly或zip fallback；完整／partial changed commit 都只將本次 updated_support_ids 標 manual，與布局及 metadata 原子採用。驗證：部分區可changed commit、invalid可確認、shared兩lane來源同步、無關S2來源保持、draft／no-op／取消／錯誤／stale不更新來源，無關S2清除不讓S1誤stale，舊target不可復活（support editor delta，含「只有正式變更採用才更新逐支人工來源」）。
- [x] 6.2 核對 Waler Editor對retained global歷史來源與stale context的處理，不在人工局部修改後恢復整體DP判定。驗證：既有Waler draft／no-op／cancel tests通過，加global失效後的人工changed及no-op場景（D5）。
- [x] 6.3 改成果樹／逐支details／diagnostics summary／scope文字共用assessment view，current unavailable與historical來源分開，提示具體missing IDs。驗證：畫面不顯示舊完整合法／最低距離／搜尋穩定為現在結論，不將保留布局一律標invalid（lifecycle「所有畫面…」）。
- [x] 6.4 讓材料摘要、主／獨立Preview及Excel／DXF／圖片使用同一retained visible scope。驗證：清除項不殘留、shared材料計兩支、無關人工布局可匯出；既有duplicate可見方案阻擋及個別invalid警告維持，不新增partial export gate（lifecycle第三條）。

## 7. 回歸、文件與OpenSpec實作驗證

- [x] 7.1 執行最近focused tests：新增impact tests及`test_main_project_editing`、`test_project_service`、`test_project_results`、`test_plan_editing`、`test_solver_input_builder`、`test_solver_operation_registry`。驗證：每項新Requirement至少有一observable場景；舊全案清除assertion改成正確精確保留assertion，不刪測試或削弱工程斷言。
- [x] 7.2 執行跨模組回歸：`test_project_state_transactions`、`test_project_persistence`、`test_project_member_elevations`、`test_support_candidate_cache_key`、`test_support_comparison_provenance`、`test_support_plural_workflows`、`test_support_projected_spacing`、`test_double_support`、`test_cad_builder_integration`、材料設定、Preview及Excel／DXF相關tests。驗證：CAD／DXF／Inventory／材料definition既有policy、ID／高程引用同步、Jack及工程score基線不變。
- [x] 7.3 執行現有architecture／module boundary tests；若修改solver_input_builder／optimize use cases等安全清單，先重讀docs/SOLVER.md並執行相應Solver regression。驗證：Domain／Algorithms未依賴UI／files，scoring／weights／candidate count／beam／seed／Jack及材料政策沒有diff。
- [x] 7.4 執行`.venv/Scripts/python.exe -m unittest discover -s tests -v`最終regression並記錄結果；GUI以有成果／無成果／manual hidden／partial／shared及Solver running實際操作驗證確認與取消；沒有成果effects的逐格編輯（含Remark及A＋A1純改名）不得彈出確認視窗，純改名引用改寫以資訊摘要呈現。驗證：失敗須釐清、已知環境限制如實記錄，不以未執行宣稱通過。
- [x] 7.5 實作驗證後更新docs/ARCHITECTURE.md的服務／狀態ownership、docs/WORKFLOW.md工程編輯／部分成果／時間、docs/SOLVER.md證據適用性說明。驗證：只更新已成立truth，不改Domain工程規則、不把新policy套到out-of-scope入口；與本proposal範圍一致。
- [x] 7.6 完成OpenSpec implementation verification：逐條對照五份delta及tasks，檢查無未授權擴張與全部已知限制，驗證D9 U1～U3已定案契約均有實作及行為證據，不以規劃就緒或format validation當成功能完成；執行`openspec validate scope-engineering-result-invalidation --strict`。驗證：spec／design／implementation一致且validation通過；未明確要求時不sync／archive或開始其他change。


## 實作驗證紀錄

- 已完成全部 34 項 tasks；五份 delta 共 26 條 requirements／80 個 scenarios 已核對實作及相關行為證據。
- 固定最終程式版本執行完整 `unittest discover -s tests -v`：2,229 項，2,220 通過、8 跳過、1 個既有錯誤，沒有 assertion failure。全套不是全綠。
- 唯一錯誤：`test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic` 在 `copy.deepcopy(workflow.snapshot)` 遇到 `mappingproxy`。以 apply 前備份覆蓋 import 的獨立檢查亦重現；本 change 未修改該 DXF workflow／測試，不將其默認修復或忽略。
- 相關 focused、transaction／persistence／boundary、158 項 Solver 回歸均通過；最終版本另在可初始化 Tk 的環境執行 5 項實際 GUI 驗收，全數通過。完整回歸的 8 項 skip 包括 7 項 Tk 環境限制及 1 項既有 DXF fixture 缺失，不以 skip 取代上述 GUI 驗收。
- 詳細對照及日誌：`tmp/scope_engineering_result_invalidation/verification.json`、`full-regression-final.log`、`baseline-failure.log`、`gui-regression-final.log`。
- apply 階段未同步主規格、未 archive、未修改 Solver 評分／搜尋／Jack／材料政策，也未實作同高程連接。
