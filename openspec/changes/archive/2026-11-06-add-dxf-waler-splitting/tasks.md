# 圍令切割實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「主要流程」「In Scope／Out of Scope」、[design.md](design.md)「方案摘要／決策對照」。未到對應任務組時，可先跳過其他規格細節。
- **P1 實作前閱讀**：依下表讀該組 design Decision 與具體 Requirement；本任務清單依相依順序執行，每組 focused tests 通過後再前進。
- **P2 需要時再讀**：來源恢復、排除、Project 保存只在第 6～7 組閱讀；Solver 搜尋細節只在共享硬規則等價驗證需要時閱讀，不修改搜尋政策。

## 實作前閱讀

以下「切割 spec」指 [specs/dxf-waler-splitting/spec.md](specs/dxf-waler-splitting/spec.md)；三份 delta 分別是[雙路](specs/dxf-double-support-recognition/spec.md)、[來源排除](specs/dxf-source-exclusion-workflow/spec.md)、[來源恢復](specs/paused-dxf-review-source-relink/spec.md)。這是後續 apply 的規劃 checklist，所有實作任務目前均未開始。本輪 planning contract 收斂只執行 strict planning validation／唯讀文件一致性檢查，不執行以下 production tests、implementation verification、sync 或 archive。

| 任務組 | Proposal 範圍 | Design 必讀 | Spec 必讀 |
|---|---|---|---|
| 1 身分與資料 | 同源多段、來源追溯 | D1、D5 資料表 | 原來源與子圍令必須可分別追蹤 |
| 2 純切割與限制 | Gate 0→Gate 1、300 mm | D2；docs/DOMAIN.md §5.1～5.3、docs/SOLVER.md §8.1／8.4 | Parent 必須先通過目標局部合法性檢查；切點必須通過長度與禁止點檢查；切割前保護事實與切割後工程事實必須分離；Station 必須綁定量測所屬的圍令 |
| 3 工程整合 | Gate 2、繼承、關係逐筆保留 | D1、D2 typed facts／station、D3 | Pre／post facts 分離；Station reference；設定繼承與連接重建；雙路 delta 全部 |
| 4 交易 | 三關順序、baseline freshness | D4 | 切割與取消必須原子提交；Pre／post facts 分離 |
| 5 再切／取消 | LIFO、pre-cancel 保護 | D5 | 再次切割與取消必須遵守後做先取消；雙路保護 |
| 6 保存／來源 | 保存續作、排除、relink | D6、D7 | 切割紀錄必須可安全保存與重建；來源排除／來源恢復 delta |
| 7 正式交接 | 只匯入現存段 | D8 | 完成匯入只交接目前現存段 |
| 8 畫面 | 一個距離欄位、eligibility 原因 | D9 | 單一距離輸入；Parent 目標局部合法性；原子提交 |
| 9 文件 | 已成立 truth 更新 | Architecture Alignment／風險 | 已驗證的相關行為 |
| 10 最終驗證 | 全部 In Scope、不變事項 | 決策對照／相容與交付步驟 | 本 change 四份 spec |

## 1. 建立 Waler 子構件身分與切割資料

- [x] 1.1 在 DXF models／`waler_identity.py` 建立 typed root／child subject 與 optional metadata，保留真實 handles、未切割舊 key 及其他角色契約；驗證新 `tests/test_dxf_waler_split_identity.py` 覆蓋同 handles 不同 child、改 display ID／順序、非法 key、既有 uncut 行為（D1／原來源與子圍令必須可分別追蹤）。
- [x] 1.2 建立 immutable `WalerSplitState`／operation／node-input 型別及純資料驗證，明定全 Review 有序紀錄、parent input reference、fresh child IDs、父子唯一與不可循環；驗證型別測試拒絕 bool 版本、重複 ID、未知父節點、非法順序與非有限距離（D5／切割紀錄必須可安全保存與重建）。
- [x] 1.3 接上 ReviewItem／confirmation lookup、signature 及現有 selection identity；驗證只確認 A1 不確認 A2、重編號不錯置設定、source-only 問題不被誤當某段已解決，並跑 `tests.test_dxf_review_confirmation`（D1／原來源與子圍令必須可分別追蹤）。

## 2. 實作純幾何與共用禁止點檢查

- [x] 2.1 在 Domain 建立共用 station／角撐偏移組合、clearance predicate 與具名 300 mm 預設，Application builder 與 `wales.Config`／evaluator 作等價委派；先讀 docs/SOLVER.md 與最接近既有測試，驗證 `tests.test_waler_forbidden_points`、`tests.test_waler_plan_evaluator`、`tests.test_waler_plan_evaluation_characterization` 的數值、issue cardinality、cfg 自訂值與 score 不變（D2／切點必須通過長度與禁止點檢查）。
- [x] 2.2 在 `dxf_import/waler_split.py` 實作 Gate 1 有限距離／最小長度解析，Gate 2 才可建立同向 A→P／P→B；新增 `tests/test_dxf_waler_split.py` 覆蓋 0、L、負值、空白、bool、NaN／inf、有限小數、最小 100 mm 等號、反向與斜向／local 座標等價，驗證不套 500 mm grid 或 1000 mm 材料門檻（D2／長度與禁止點、固定 Gate 順序）。
- [x] 2.3 建立 committed Review→qualified forbidden-point adapter，重用 formal relation／高程資格與共用 Domain 組合，每點附 source member／relationship identity 及 typed Parent station reference，缺必要事實不能 fallback 空清單；驗證 299.6／300／300.4 mm、Strut／formal Brace／CornerBrace 衍生點、線段外有效偏移與完整來源證據（D2／長度與禁止點、Station reference）。
- [x] 2.4 新增 pure `ParentEligibilityAssessment` 與 immutable `PreSplitProtectionFacts`：由 committed target／structured dependency closure 評估正式線、authority、identity／lineage、用途／高程、必要 terminal／finite relation、禁止點完整性與相關有效雙路 baseline；驗證 Parent provisional、formal 但 terminal ambiguous、必要高程／禁止點不完整均 Gate 0 拒絕，合法目標但其他 root 有 blocker 仍可檢查，未確認／合法材料備援不被新增 gate 封鎖（D2 Gate 0／Parent 目標局部合法性）。
- [x] 2.5 接上 Gate 0→Gate 1 的前置順序與 frozen evidence，不能先 child creation／reassignment／cleanup；驗證 committed p=10000、d=10100 時 child factory／terminal rebuild 完全未被呼叫、假設 staged relation 消失仍不能放行、完整空集合與建立失敗可區分，post facts 無法覆寫 pre facts（D2／Pre／post facts 分離、禁止循環驗證）。

## 3. 整合子段設定與完整工程關係

- [x] 3.1 替 canonical finite-contact-line／terminal evidence／`StrutTerminalTopology` 接入 D1 typed Waler subject，原 handles 僅作 provenance；驗證不同子段不能因同 handles 得到相同 exact pair，未切割 source evidence 仍等價，並跑 `tests.test_dxf_brace_waler_extension`、`tests.test_dxf_waler_contact_face_recognition`（D1、D3／雙路第一項 Requirement）。
- [x] 3.2 實作 Gate 0 合法父段的初始材料、有效高程、層別、寬度、背填及 authority 繼承，將 parent 高程保存為 dormant、child key 接到 `member_elevations.py`／`elevation_context.py`，現有 child 材料／正式線／尺寸編輯同步 node inputs；驗證必要高程缺失在 Gate 0 拒絕、一段改值不改 sibling、沒有 group-history 補值、先調尺寸再切與再切後修改不重複位移，既有缺值失效紀錄仍保留可取消，並跑 member-elevation／formalization／contact-adjustment focused suites（D3、D6／Parent eligibility、設定繼承與連接重建）。
- [x] 3.3 只在 Gate 0／Gate 1 成功後建立 `PostSplitStagedFacts`，以共用 canonical-line core 重建 Strut／Brace／CornerBrace child targets、Brace baseline、child-local station refs／禁止點與限制來源；逐筆對照 pre-split 必要有效 relations，不以 stage 剩餘 edges 縮小範圍。驗證 Parent 12000／cut 8000 用於 Gate 1，後段 child 4000 用於 Gate 2、各值綁正確 subject／line；支撐／斜撐不移動、必要 finite target 不唯一／消失／錯指即整筆拒絕，角撐 before／after 不硬拷（D2～D3／Station reference、Gate 2 consistency）。
- [x] 3.4 在切割及還原 stage 比較 frozen before／after 的完整 valid auto／manual source-pair 集合、partner、origin、exact Waler child topology 與 SharedLayoutGroup／共享語意；新增 pair 中間切割拒絕、兩 lane 同側通過、反向軸等價、同 source pair 但錯 child／共享消失仍拒絕，以及無關既有失效紀錄不全案封鎖測試，跑 `tests.test_dxf_manual_double_support`、`tests.test_double_support`（D3／雙路第二項 Requirement）。
- [x] 3.5 在既有工程 mutation rebuild 中重驗受影響現存切口與 child references，沿各命令既有完整但有 blocker／integrity failure 分流；驗證後續接點／高程／尺寸修改不得留下過期合法切口，Complete 受阻且無誤改 sibling（D3／設定繼承與連接重建）。
- [x] 3.6 補 Gate 2 防循環與零部分成功驗證：Parent 原本合法／300 mm 通過但任一必要 relation 在重建失效必須拒絕；新 child 交會不能回補原缺失 Parent relation；前置關係 disappearance／reassignment 不得改寫 pre evidence。另以 child-local 新切口端點 reference 檢查 post-split 禁止點，新增 current 限制不足 300 mm 仍拒絕，不將其他原有端點當切口，兩個 children 均合法才可產生 commit plan（D2～D3／Parent eligibility、Pre／post facts 分離）。

## 4. 接上 Workflow 原子切割命令

- [x] 4.1 在 `review_workflow.py` 實作固定 Gate 0→Gate 1→Gate 2 的 plan／commit；plan 保存 Parent assessment、immutable pre protection facts、Parent input／forbidden evidence／有效雙路 baseline／revision／fingerprint／history signatures、post staged facts 與單次 token，commit 重驗完整必要相依未 stale；驗證一次成功只增一次 revision、換選取不換目標、任何保護 evidence 改變整批拒絕、重送／非空 pending 不 mutation，不能以 post facts 更新舊 proof（D4／原子提交、Pre／post facts 分離）。
- [x] 4.2 Gate 0／Gate 1 未過不得進 child factory；Gate 2 完成 world／local result、切割 state、高程、problems、ReviewItems、候選 store 及 valid confirmations 後才 swap；以故障注入驗證必要 relation、雙路、association、confirmation、candidate projection 及 adoption 失敗均完整 rollback，原有效無關確認保留、新 children 未確認（D4／三道 Gate、原子提交）。

## 5. 支援再次切割與局部 LIFO 取消

- [x] 5.1 將任一合法 active child 作本次 Parent，重新以 committed child line／station reference 執行三關，維持 fresh node IDs 與全 Review 成功序列；驗證 20000→8000+12000→8000+5000+7000、root 12000 已轉 child 4000 再切 4100 因 100 mm 拒絕、先切不同 roots、失敗不入 stack、hidden parent 不可再切（D2、D5／Station reference、再次切割與取消）。
- [x] 5.2 實作 cancel-last stage／commit：pop 前保存 committed child subjects／有效 relations／constraint與 forbidden implications／other-source dependencies／完整 valid 雙路的 immutable pre-cancel facts，再恢復 frozen Parent input／高程；驗證逐筆安全轉接、依賴消失／錯指／有限交點失效則整筆拒絕、不能先丟 child edge 再免檢，保留無關後續修改、不恢復舊確認、無紀錄 no-op（D4～D5／LIFO、取消前保護、雙路保護）。
- [x] 5.3 支援 dormant／requires_review 切割紀錄的 LIFO 移除，不解除來源 exclusion、不啟用跨內容 child；驗證排除期間取消後來源仍排除、還原時只重播剩餘操作，無 redo 分支（D5～D7／再次切割與取消、來源排除 delta）。
- [x] 5.4 驗證已有 blocker 的最後切割仍能安全撤回，cancel 不要求 children 先通過新切割 Gate 0，也不對已移除切口重套 300 mm，但當前有效 child dependencies／雙路和其他現存切口均保護；失效資料不能自動復活為合法權限（D5／已失效切割可安全撤回）。

## 6. 保存續作、來源排除及恢復

- [x] 6.1 在 Review serializer／parser 加 optional `waler_splits` v1，捕捉 hidden parent input 並避免 `capture_manual_overrides()` 以 root key 捕捉重複 children；與既有 `center_elevations` 互相引用驗證，驗證舊缺省、空資料、未知版本、循環／碰撞資料明確拒絕且不丟資料，Project schema 5／Review 2 不變（D6／切割紀錄必須可安全保存與重建）。
- [x] 6.2 將 recognition→root manual input→有序切割／node inputs／高程→dependent repairs→derived state 作成唯一共用 replay adapter，接 cache、disk Resume 及 source restore；每筆以已驗證 replay prefix 作前置 baseline，依三關先保護後建 children，不能以後置 child／repair 回補前關，也不保存／重用 runtime proof 為 authority；驗證三段、獨立材料／高程、manual formalization、背填、依賴 child 的 CornerBrace、顯示改號與取消順序等價，工程 replay 失敗保留意圖及 blocker（D6／切割保存、來源恢復第一項 Requirement）。
- [x] 6.3 在 `source_exclusion.py`／Workflow／source protection 支援可證明 lineage 的 root-atomic exclusion，清單／Preview 同 root pending 一致，仍只一次 full recognition；驗證只選一段整組排除、同源去重、無 lineage 的 shared handle 仍拒絕、還原重播及其他 root 不被加入，並跑現有 source-exclusion suites（D7／來源排除 delta）。
- [x] 6.4 在 `review_recovery.py`／planner 將合法 lineage 投影成原來源 critical matching subject，維持原唯一性／候選不重用；驗證 Exact Match 不重建、不二次確認，多段不競爭同一 candidate，changed-content exact root requires_review／geometry-only disabled、child 設定／高程不灌入候選 root、recovery 取消完整保留原狀，並跑 `tests.test_dxf_review_recovery`（D6／來源恢復全部 Requirements）。
- [x] 6.5 接上 ProjectSerializer／Save 既有結構驗證，確保完整保存切割與高程 reference、非法資料在任何 temp／backup／managed DXF 寫入前拒絕；驗證 paused Save／Open／Save As round-trip、既有檔案及 dirty 失敗保護，Completed Open／Save 不呼叫 recognition／replay／Solver（D6／切割保存與正式交接）。

## 7. 正式 Project 交接與數值一致性

- [x] 7.1 在 DXF port／`models.py` conversion、`project_elevation_values()`、`constraint_sources.py` 與 `engineering_dxf_binding.py` 交接 active leaves 及完整 child→runtime→正式 ID mapping；驗證 Append 撞號與 Replace、父段不重複、高程／Brace／Strut／角撐限制均指向正確新段、支撐 Zoning／型式維持，跑 `tests.test_dxf_review_application`、`tests.test_support_design_roundtrip`、`tests.test_dxf_constraint_sources`（D8／完成匯入只交接目前現存段）。
- [x] 7.2 在完成前重驗全部 active cut proof，使用與正式 input 一致的投影／禁止點精度檢查整數 XY 正規化，不能以 clipping 放行；驗證斜向／非整數切點、角撐小數偏移及正規化導致避讓不足時安全拒絕，正式 row shape／Solver DTO 不新增 lineage 欄位（D2、D8／禁止點與完成交接）。
- [x] 7.3 驗證兩段各自進既有 Waler input／single／global eligibility，RC 仍沿原不搜尋政策，歷史保存／匯出不重播切割或重算；使用實際 port 測試而非只檢查新增欄位，確認無 Solver scoring／candidate／seed 變動（D8／完成交接、不變事項）。

## 8. 加入最小操作視窗與正常投影

- [x] 8.1 在 Dialog 修改工具接 Workflow／pure Parent assessment 與「切割圍令」，只顯示距起點 mm 一個輸入、唯讀方向及切割／取消；UI 不以全案 `can_import`／顏色／formal 旗標自行判合法，按下直接命令、不新增 preview／確認頁；驗證不合法 Parent 停用或命令拒絕並有白話原因、無關 blocker 不誤停用、空／非法值、取消／X、開窗後 eligibility 改變 stale 拒絕及重送（D9／單一距離輸入、Parent 局部合法性）。
- [x] 8.2 加全 Review「取消切割」入口與最後父段唯讀提示，無紀錄停用，操作後使用同一 committed snapshot 刷新清單／問題／工程資訊／Preview，保留 viewport；驗證同 handles 子段可各自選取／確認、舊 parent hit target 失效、取消恢復父段且 selection 不誤用另一 root（D1、D4、D9／身分、原子提交、LIFO）。
- [x] 8.3 以實際 Tk／既有 UI harness 人工確認小視窗只有一個可輸入欄位、正常錯誤原因及三段→逐次取消流程，含第一／第二層與有效雙路拒絕；保存可重現的驗證記錄，環境若不能跑 GUI 須回報未驗證項目，不以 mock 冒充視覺驗證（D9／單欄 UI 與既有 Preview）。

## 9. 更新已驗證的長期文件

- [x] 9.1 功能／lifecycle 驗證通過後，局部更新 docs/DOMAIN.md 的切口 300 mm 邊界、docs/ARCHITECTURE.md 的 root／child identity 與 owner、docs/WORKFLOW.md 的切割／取消／replay／恢復；README 只補入口。docs/SOLVER.md 僅記共用 predicate／預設來源的等價實作，不改工程／搜尋政策；驗證內容與已通過 scenarios 一致、沒有把其他 change 寫成已成立（提案 Impact／實際長期 truth）。

## 10. 最終回歸與 OpenSpec 驗證

- [x] 10.1 執行架構 boundary suites：`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_app_dependencies tests.test_presentation_module_boundaries -v`；驗證 Domain／Algorithms 無 DXF 或 UI 依賴、新 pure helpers 不依賴 Workflow／Tk、public exports 不擴大（Architecture Alignment）。
- [x] 10.2 執行 Waler regression：`.\.venv\Scripts\python.exe -m unittest tests.test_waler_plan_evaluator tests.test_waler_plan_evaluation_characterization tests.test_waler_forbidden_points tests.test_wales_tail_adjustment tests.test_optimize_waler tests.test_waler_global_reliability -v`；驗證共用硬規則等價、issue 次數及 score／候選政策維持（D2／Solver 不變事項）。
- [x] 10.3 執行完整回歸 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`，以修改前既有失敗基線區分，所有本次 regression 需修復；不能刪測試或降 assertion，記錄實際結果與未解決限制（全部 spec／final regression）。
- [x] 10.4 逐項執行 OpenSpec implementation verification，核對本 change 四份 spec scenarios、tasks 與 proposal scope，執行 `openspec validate add-dxf-waler-splitting --strict`；確認沒有跨內容偷套、來源遺失、無關修改或未驗證行為，產出驗證摘要後才考慮 archive，本任務不自動 archive（Definition of Done）。
