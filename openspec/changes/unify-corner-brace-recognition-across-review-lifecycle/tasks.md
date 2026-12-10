# Tasks

## 實作前閱讀

- **P0 現在必讀**：[proposal 快速摘要、範圍、不變事項](proposal.md)、[design D1／D2／D6／D6.1](design.md)。本案包含 B 的完整退役，不以只修普通 Resume 結案；兩案責任與證據交接依 D6.1。
- **A 基線**：design「背景與已確認證據」、D2；core delta R9／R10，固定目前工作樹，不重用過時 corpus 數量。
- **B 證據與權限**：design D1；scope delta R1／R4–R6、core R1、visible R6。
- **C 來源與核心**：design D2／D2.1／D3；scope R1–R3／R5、visible R1／R2、core R1／R2／R8、G1／G4；3.1.1–3.1.3 先補 mixed-style，再接其餘來源／旁路；未修改主規格的 seeds／frame／finite Terminal／Ownership。
- **D 相容性接線**：design D4；visible R6／R9、core R10；既有 repair、elevation、confirmation 契約；完整 Y1A 驗收移至 E 5.4。
- **E 模板／生命周期**：design D4／D5／D6.1；T1／T5／T7、G5、core R10；主規格未變的 T2–T4／T6／T8 完整來源及獨立性；5.1–5.3 完成後才做 5.4／5.5。
- **F 退役與回歸**：design D6；core R8–R10、scope R6；proposal 驗收與停止條件。
- **P2 需要時再讀／可先跳過**：Solver、材料、全域增量重算及雙圍令指紋優化不在本案；其他 active change 不修改。

B–E 各組修改時同步遷移與本案新行為衝突的內部 route assertions，保留工程、來源、人工及原子性 assertions 並執行 focused tests；F 6.2 是最終清查，不延後到 F 才處理全部 route 測試。完整相容性是正式切換前 Stop Gate B，不是開始 Apply 前須已完成的實作成果。

本次已經使用者授權續作 Apply。A／B 原 7 項完成紀錄及原驗證範圍保留，新增項按各自當次證據勾選；focused tests 不代表 Stop Gate 已通過。正式入口仍等 Gate A／B 後才切換，其他未完成項不預先勾選。

## 目前狀態

歷次 Apply checkpoint 原文已移至 [apply-log.md](apply-log.md)；本節只記目前狀態，每次 checkpoint 更新本節並在 apply-log 追加簡短紀錄。

- **進度**：18/30。Stop Gate A 已通過（2026-12-10，見 apply-log）；Gate B／C 未通過；正式 dispatch 未切換，舊入口未退役。
- **下一項**：D 4.3（manual body-selection／reference-template 接同一當次來源及工程關係查核）。
- **待 E 決定（Y29 第一層）**：兩組 5 線 composite 角撐（`16A289…`、`16A28F…`）位於開挖轉角，admission 關係 hard-valid，但共用連接 builder 無法唯一確認接點（`CORNER_BRACE_CONNECTION_INVALID` warning）。`16A28F` 遷移前即如此；`16A289` 遷移前為 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED` error，現為正式角撐＋warning，使用者 2026-12-10 接受。轉角連接無效是否應擋完成，於 E 對兩支一併決定。
- **已知未過測試（歸 6.1）**：`test_corner_brace_ownership_comparison.test_raw_and_piece_namespaces_compare_full_same_physical_proof`：產品 dispatch 下 Resume 的 protected root 走舊算法，多出重疊 fragment 與被拒 Body 的端板證據；同檔 staged 版通過。正式 dispatch 切換後須通過，不得放寬。
- **待 D／E 檢視**：`_corner_brace_scope_context` 中任一無法解析的確認／引用會把全域 `unknown` 設為 True，使整份 Review 的角撐 authority 不完整（Y1A 52 支→0 正式）。依 design 屬保守行為，但影響面大，需在 D／E 確認是否應限縮到單一 root。
- **已知既存問題（非本案）**：量測工具 `tools/measure_global_waler_candidate_pool.py` 組 Project 時不填中心高程，Solver input 一律被高程 gate 拒絕；與角撐路徑無關。
- **保留追蹤**：Y05 第一層 18 個 INSERT `root_or_usage_unproved`（經 Gate A 查明為 S-BEAM 上內容屬托梁的角鋼拉桿，正確拒絕）；Y05 第三層 9 個角撐身分碰撞標記（D7）；原人工單來源圍令重播失敗。
- **2026-12-10 決定**：Y05 第三層 fresh 與 cached／disk 差 `D8E／DA9`、`106A／1085` 六筆 Waler error 及兩列來源 Review，視為恢復一致性 bug，由 5.5 修正：相同有效輸入恢復後須重現相同診斷與 blocking。不改診斷粒度或來源排除政策、不保存失敗分組、不補零。

## 1. A：固定目前來源與工程基線

- [x] 1.1 在獨立 tmp 證據目錄固定目前 source／code／assets hashes、Python／OS／Tk、layer roles、完整 World／Review／state／completion／confirmation 及正常成本；保留現有 A0／A0b diff，不覆寫 DXF／golden／saved corpus。驗收：manifest 可重現且與現版輸入相符，性能與觀察計時分開。（D6；core R9；證據：`tmp/unify_corner_brace_review_lifecycle_20261209/before/`、`initial-worktree.patch`；四素材 manifest-before／after 均無變更，單次成本不作效能驗收）
- [x] 1.2 固定所有正式舊入口與 consumer 清單：`Importer.convert` 直接／routes 分支、activation protected／fallback、raw Body／near-terminal、legacy axis refinement、dedup／catalogue、repair／elevation／templates／CLI。驗收：逐入口列實際 caller、當前支持的來源類別及應保留的相容性 reader，與 design 已查接點一致，不能只列名稱含 legacy 的函式。（D2／D3；core R8；證據：`tmp/unify_corner_brace_review_lifecycle_20261209/caller-audit.md`、`caller-inventory.json`）
- [x] 1.3 對當前 Y1A、Y05 第一／第三層、Y29 第一層逐來源建立遷移 ledger；特別核對既有 composite／constituents、direct caller、nested／style／有效變換，將歷史六組索引對回真實來源。驗收：每類都有來源／owner／幾何／端部／關係／診斷 prospective 對照及缺項；至少一組當前 composite 明列 aggregate 計算身分、全部 atom→raw→leaf／constituent→owner 對應及跨 constituent Body／cut，另列跨 owner／權限拒絕控制；無被排除 Y29_test 替代、無 raw 來源遺漏。（D2；scope R1／R5、core R9；證據：`tmp/unify_corner_brace_review_lifecycle_20261209/source-ledger/`、`historical-composite-map.json`；另錄 S-BEAM 明確分類控制，59 constituent 組有 2 個 prospective Body／4 cuts，逐 raw／atom 來源完整且跨 owner 負例拒絕。Prospective 關係僅是 final World finite-line control，缺 staged candidate scope 已明列，仍須 C 重新驗證，不代表 Gate A 通過）
- [x] 1.4 重現並分類最近 scope／route／restore 與原 Y1A 完整初始化失敗，保存原斷言與首次 log；建立需按本案新行為遷移的「protected → legacy」內部斷言清單。驗收：不把 71 tests 的 1 failure 或 Y1A disk Resume 確認失敗當通過，不刪除工程／原子性檢查。（D6；core R9／R10；證據：`tmp/unify_corner_brace_review_lifecycle_20261209/baseline-scope-route-restore/` 為 70 pass／1 failure／0 errors／0 skips；`baseline-y1a-original/` 在原 line 97 disk Resume 確認斷言失敗；內部斷言清單見 `caller-inventory.json`）

## 2. B：分開來源幾何證據與採用保護

- [x] 2.1 調整 `corner_brace_scope` 及 Workflow context 的最小 typed decision，分開 source geometry 缺項與 adoption／relation 保護，保留真實 authority／owner／status。同步測 fresh／initial 0、active 0 record、confirmation-only、saved-converted-only、material-only、manual／pending／excluded。驗收：相同幾何不因保存旗標改資格，不把 protected／unknown 洗成 auto-only。（D1；scope R1／R4、core R1；證據：`tests/test_corner_brace_scope_assessment.py` 8 tests；`tmp/unify_corner_brace_review_lifecycle_20261209/stage-b1-all-current-scope/` 79 tests 僅原 metadata payload 失敗，其餘 78 pass。保守 combined gate 暫留供分段遷移，未切換正式入口）
- [x] 2.2 接通 visible／tolerant bundle、root audit／provenance、body-unit scope consumers，讓它們消費正確種類的 proof 而非照抄頂層 safe 旗標。同步測 foreign root／owner／token、缺 raw／leaf／coverage、style／transform 矛盾及局部 proof。驗收：完整同來源可計算，缺項不猜配，不擴張原有限 authority；其他角色不變。（D1；scope R1–R5、G1；證據：`tests/test_corner_brace_geometry_input.py`、`tmp/unify_corner_brace_review_lifecycle_20261209/stage-b2-producers-migrated/` 132 pass／0 skips。純來源入口與原 combined-gate 產品入口分開，C–F 通過前不正式切換；較大的歷史 oracle 回歸另列）
- [x] 2.3 保留 source exclusion、pending disposition、正式同高程／finite relationship 及完成 gate，明確幾何計算不得產生無權 formal／attachment／adoption／forbidden point／Project／Solver 效果。同步測不同分區／owner、各自有效同高程且幾何合法仍可連接，以及缺值／requires-review／不同高程不能連接；前者不授權來源合併。驗收：可靠本體與正式連接分開，excluded 不復活，零／多關係、跨高程及真正來源錯誤仍阻擋。（D1；scope R4／R6、core R8；證據：`tmp/unify_corner_brace_review_lifecycle_20261209/stage-b3-engineering-boundaries/` 68 pass／0 skips，涵蓋 source-only 無發布／Project／attachment 效果、同高程／跨分區、原 finite gates 及 module boundaries；正式切換後仍需 Gate B／F 全量重驗）

## 3. C：遷移全部既有來源與工程旁路

- [x] 3.1 在 Importer 原展開／source-row 接點補一般 LINE／polyline／INSERT／nested／有效 transform／style 的統一有限輸入，保留原 bits／leaf／path／coverage；依下列 3.1.1–3.1.3 分離整組可評估性與逐支持組去重。同步測 layer0／BYBLOCK／BYLAYER、rotation／reflection／scale、fragment 反向重排／正 gap。驗收：不符合模板仍可完整核心辨識，mixed-style 不需整 root 共同 style／全部吸收，無新增格式猜測／snap／重新套 transform。（D2／D2.1；scope R1–R3／R5、visible R1／R2、core R1／R2；一般來源格式與 mixed-style 的 producer／audit／trace／consumer 已通過 3.1.1–3.1.3 對帳；最新 stage-c14-null-bundle-regression 95 pass／0 skips，實際 source-only staged 舊算法故障注入及完整 Y05 證據見 3.1.3；正式 dispatch 仍待 Gate A／B 後切換。）
- [x] 3.1.1 調整 scope／visible／tolerant input、獨立完整 audit、replay trace 及直接 consumers，分開「完整既有來源組可靠」與「逐支持組 exact／直接近似去重成立」，不再以 whole-root `common_styles`／全吸收決定整組資格；重用現有幾何 helpers，不複製第二套算法。驗收：完整 atom→全部 raw→leaf／constituent→owner／authority 對應，去重與未去重支持共同送 seeds／Body／graph／端部與 catalogue，LINE 顯示 pattern 不增刪幾何；unknown／矛盾 style／visibility、foreign root／token／owner、缺 coverage 仍拒絕不安全採用或 abort。重跑原 B 2.1／2.2 相關 focused assertions，不把既有勾選當新增契約完成。（D1／D2.1／D3；scope R1／R2／R5、visible R1／R2／R9、core R1／R2；證據：`stage-c8-source-contract-final/` 247 pass／0 skips；`stage-d1-stable-identity-focused/` 129 pass。產品暫留的 common-style dispatch guard 僅供 F 前舊入口，不是新來源 producer／audit／trace 的資格。）
- [x] 3.1.2 補 mixed-style focused tests：exact duplicate／reverse／covered／partial overlap／exact adjacency、合格近似、距離／漂移／尾端在 ε 下方／等號／上方、不合格近似與獨立 offset／短支持仍保留、任意正 gap／1 ULP／subnormal、近似鏈、原始反向重排；另測 patterned LINE 與真正斷線、未知／矛盾屬性及跨真實邊界反例。驗收：重疊只計一次且來源全保留，未去重不拒絕可靠整組，不補 gap、不增加 width／排名／Terminal／Ownership 票數，不改 seed／selected 短線資格、數值或真正 blocker。（D2.1；scope R2／R5、visible R1／R2、core R2；證據：`tests/test_corner_brace_mixed_style_input.py`、既有 tolerant boundary／core／finite Terminal assertions；上述 247 pass。`stage-c5-full-boundaries/` 原 115 tests 的 149-root Ownership oracle 等 114 pass，唯一 usage fixture 失敗已於最新 247 tests 修正並重驗，不能把原 run 改稱全過。）
- [x] 3.1.3 用當前 DXF 及實際 operation 重跑 CB1／F9E 與 Y05 第一層完整來源，舊 recognizer 呼叫即失敗。驗收：CB1 全 20 CONTINUOUS＋4 已解析 patterned 的原 leaf／bits／coverage 均可回查，不只取原 6 條 selected；完整候選／支持／反證與下游消費可追溯。對 A 基線 65 支逐唯一工程身分核對 Body、工程線、admission、Terminal／Ownership、formal／relationships、選項／catalogue、完整 World／Review／state／診斷／completion，所有未正式來源亦有 ledger；差異逐項解釋，未解則 Gate A 停止。不按 handle／線型白名單、刪旁證、改 DXF／golden／saved corpus 或只恢復總數過關。（D2.1／D6；core R9、scope R5、visible R9；證據：`tmp/unify_corner_brace_review_lifecycle_20261210/y05-source-accounting-closure.json` 及所列完整報告鏈；原65支保留、現74支，CB1全24 raw／coverage可回查，54個World欄位為39 exact／15逐項對帳，完整Review／state／debug／設定／completion及97個route＋5個原unsupported來源均有紀錄；95 focused pass／0 skips，C14與C12完整快照exact。18個scope未解保留error供3.2處理，不以此放行整個Gate A／B。）
- [x] 3.2 遷移 `_merge_related_line_groups` 的既有散線／composite 來源契約，區分 aggregate 計算身分與原 constituent root／owner，保留已證明的既有 grouping 及跨來源反證；以完整 atom→raw→leaf／constituent→實際 owner／authority 對應驗證 bundle／trace，而非直接移除 root guard。同步測六組實際索引、合法 assembly 跨 constituent Body／cut、共享／不同 owner／高程、preserved subjects 前後與 body=0。驗收：同計算 scope 才依既有規則 union，清冊不授權跨真實來源／權限等邊界合併，resolved style 另按 D2.1，不創 joined owner、不改寫 leaf root／拆 leaf 掩蓋問題、不將原合法類別全改 unsupported。（D2／D2.1；scope R1／R5、core R1／R8／R9、visible R1、G1；證據：`tmp/unify_corner_brace_review_lifecycle_20261210/actual-assembly-checkpoint.md`、`stage-c15-actual-assembly-matrix/`。六組歷史索引對回現圖，20條索引現存15條分12／1／2三組，59條組有2 provisional Bodies／4 finite cuts；原線／bits／leaf／owner完整，body=0仍保留。Y29兩組實際composite亦通過；shared saved owner保存前後核心exact，不同owner同零／不同高程拒絕借原assembly。58 focused＋105相關回歸pass／0 skips；只修trace依各constituent檢查已存在保護證據，不創joined authority。S-BEAM為明示corner-role control，非預設正式World或整個Gate A／B。）
- [x] 3.3 為 direct Importer／既有 CLI 與 helper caller 接上 Importer-owned standalone operation 證據及共用核心，不假造 Workflow absence proof。同步測有／無明確 elevation context、exclusions／source protection、失敗／close。驗收：在相同有效 inputs 下與 Workflow 工程結果一致，無 caller 專屬舊 recognizer。（D2；scope R1／R6、core R8；證據：私有 `DXFImporter._convert_with_standalone_operation` 於同一 operation 內呼叫既有 `finalize_result_body_dispositions`，公開 `import_dxf`／CLI dispatch 待 6.1；`tmp/unify_corner_brace_review_lifecycle_20261210/stage-c17-standalone-handoff-parity/` 實際 Y1A 與 Workflow staged 只差 Workflow 專屬 `_corner_brace_review_guard`，52／52 及全部處置 exact、來源 manifest 不變；standalone handoff／input 及相關 89 tests pass／0 skips。CLI `tools/measure_global_waler_candidate_pool.py` 在原 convert 路徑同樣因未填中心高程被既有 gate 拒絕，屬既存行為，測試如實驗證，不補 0。）
- [x] 3.4 將 activation／recognition 的 Body、admission、G1–G4、finite Terminal／Ownership 與最終關係收斂到同一 evidence 流，移除私有 staged 路徑中的 protected Body／近端板算法差別；不改排名或 resolver 政策。同步測 CD52C 40.457 mm gap、零端板、跨組共板／支持互斥、同分／多關係、成功與失敗單位共存。驗收：實際 finite cut 一致、raw 停止線仍在 graph、finalizer 不重複、真正歧義保留。（D3；core R8／R10、visible R7、G1／G4；證據：`tests/test_corner_brace_staged_protected_parity.py` 實際 Y1A confirmation-only protected 與 fresh 的 Body／成員／連接／處置／訊息逐筆相同、CD52C `terminal_plate_evidence` 相同、finalizer 每 operation 1 次；staged legacy 分支只剩產品 route 可達，於 6.1 刪除。全部角撐測試＋boundary 713 個回歸中 6 個 WIP 既存失敗：5 個已依使用者決定修正（Y05 第三層凍結基線更新、finite adapter 拒絕測試改打 `geometry_proved`），餘 `test_corner_brace_ownership_comparison` 產品路徑 fresh／Resume 差異歸 6.1，見 apply-log）
- [x] 3.5 遷移 legacy axis refinement、generic dedup mutation、source catalogue／candidate-point 與 repair 共用工程 predicates 等旁路。驗收：每個 A 清單接點均能追到同一 finite evidence，無複製第二套算法、50 mm 鄰近候選冒充 cut 或旁路捏造正式關係；原工程數值／等號及其他角色回歸保持。（D3；scope R6、core R2／R8；證據：staged 路徑上 refinement 的 legacy 分支只處理無 Body evidence 候選、generic dedup 只處理非 canonical root、catalogue 對 canonical root 取最終候選，而 staged 只產生 canonical 或具名 unresolved，三者皆不可達；repair 以共用 `build_corner_brace_connections` 重驗。`tmp/unify_corner_brace_review_lifecycle_20261210/stage-c18-bypass-retirement/` 四份素材故障注入：舊算法 0 次、dedup 無非 canonical 角撐、catalogue 全為 canonical 且帶 Body、每支正式角撐皆對應 admitted Body 與 hard-valid 關係；Y1A 52/52、Y05_1 74/74、Y05_3 76/76、Y29_1 75/73 與既有紀錄一致。新增 `tests/test_corner_brace_bypass_retirement.py`（Y1A，反向控制：legacy 時 3/4 斷言失敗）。不需改產品程式；產品 route 的 legacy 分支於 6.1 刪除）

**Stop Gate A：來源覆蓋與工程正確性**

> 2026-12-10 審查通過，使用者接受 Y29 `16A289` 判定變更；證據見 apply-log「Stop Gate A 通過」與 `tmp/unify_corner_brace_review_lifecycle_20261210/gate-a-review.md`。

A／B／C 的逐來源 evidence 及 focused tests 必須證明全部既有合法來源有統一轉接、raw／owner／coverage／反證完整、finite hard gates 保持、無合法構件無理由消失。缺轉接就停止該 gate；不能以 unsupported 全拒絕、舊 runtime fallback、修改 DXF／golden 或保留部分遷移結案。通過前不切換最終產品入口或刪除舊函式；驗收可在實際 operation 的私有 staged 接點執行，不新增 public 新舊開關。

新增 mixed-style gate：3.1.1–3.1.3 全部有證據，完整可靠集合不因個別未去重消失，producer／獨立 audit／trace／最終 consumer 不再暗含整組共同 style。CB1 全 24 條、Y05 第一層逐支 65 支及未正式來源完整對帳；exact／近似／正 gap／未知及真實跨界負例保持。真正歧義、同高程與人工保護不被幾何成功解除；不得只比支數、只跑純幾何控制或修改 expected 取得通過。

## 4. D：穩定工程身分、人工／設定與確認

- [x] 4.1 調整 physical target／scope identity 的最小內容投影，分開易變保存標籤與真實 source-owner／manual target boundary；驗證既有 body／unit／候選唯一對應。同步測保存標籤不改 key、真不同 root／來源／權限對象必不同、同 handle 兩個合法單位及偽造 Body。驗收：不只是刪 authority 欄位或以新 hash 自動授權。（D4；visible R6、G1／G5、core R10；證據：`corner_brace_scope._physical_source_scope_identity` 以 `corner-brace-source-v1`（實際 root／handles／owner／leaf）與 `corner-brace-target-boundaries-v1`（外來人工目標）組成 scope 段，排除高程紀錄／確認／saved reference 等 bookkeeping；adoption 仍由 `_scope_mapping_authority_known` 等當次查核。focused：`test_corner_brace_stable_source_identity` 4 項（標籤不改 key、外來 owner／人工目標仍區分、unknown 不能借 key 映射、舊 proof 不重用）、`test_corner_brace_body_group_selection` 兩個合法單位來源／signature 互斥、`test_corner_brace_source_models` 等偽造 Body 拒絕。實際資料：Y1A fresh 與全部確認後 protected 的 156 Body／admission／52 formal signature 完全相同且唯一（`test_corner_brace_staged_protected_parity` 新增）；Y05_3 完整路徑 602 Body／602 admission／76 formal signature 全唯一；D7 的 9 個碰撞已於先前 checkpoint 歸零）
- [x] 4.2 接通當次 replay trace／elevation binding producer、`review_design_key`、原分區／型式／高程 resolver；舊 inspectable payload 僅由 reader 做完整唯一對應。同步測舊 namespace、缺 saved/current trace、多對一／一對多、clear／requires_review、cross-role 及序列化／交接；補本案受影響入口提交後，以同一 resolver 核對 member elevations／bindings／World context 的有效值及安全狀態與最終關係／Review 一致，不要求 dormant／runtime records 字面相等。先定位差異再局部收斂，不預定新增共同 finalizer。驗收：原 assignments／值／status 保留，不新增 schema／persistent alias／自動重分區，沿用 A0b 不重做。（D4／D6.1；visible R6／R9、core R10；證據：WIP 已接通 producer `_produce_corner_brace_elevation_bindings`、`review_design_key`、`review_design_elevations`；focused 81 項通過（舊 namespace／local alias、缺 saved/current trace、多對一／一對多、clear／requires_review、cross-role、序列化與交接）。提交後一致性：`probe_elevation_consistency.py` 以 staged 入口在 Y1A／Y05_1／Y29_1／Y05_3 的 fresh／cached／disk，比對 Workflow resolver `_elevation_state()`（含設計分區投影）與 World `elevation_context` 對全部角撐／圍令／支撐的有效值及 requires_review，0 差異；每條正式連接三構件 `same_member_elevation` 成立；同 Body signature 的角撐 Resume 後有效值不變。無差異，故未改產品程式。`test_corner_brace_design_owner` Y1A disk Resume 測試新增同一核對，反向控制（World 讀值偏移 1 mm）會失敗）
- [ ] 4.3 將 manual body-selection／reference-template、原 adopted line／targets／offset／station 接同一當次來源及工程關係查核；保留 template 專屬不要求 saved Body 的契約。驗收：兩類正例及缺項／unmapped／同 label 不同 subject／pending+excluded／restore 均有 focused tests；成功不污染失敗，無唯一則保留原資料，不改選 automatic、不回舊算法。（D4；visible R6）

- [x] 4.4 修正必要的圍令散線保存／恢復來源 owner 上下文續接。先定位 Y05 第一層原產品分流與 staged source entry 均有的退化，再沿現有來源／保存資料作最小接線；同步測可靠候選、原未採用來源、缺項／多 owner／移組／不同高程／排除／stale／changed-content／abort。驗收：同 inputs 不再失去兩組 Waler 待選來源，不新增十筆未配對與十筆辨識失敗；原權限競爭仍阻擋，不改幾何或數值、不猜 owner、不新增 schema，完整 World／Review／state／catalogue／diagnostics／completion 對帳。無法由既有資料唯一證明則停止。（D4 補充、core R10；證據 `stage-d6-summary.md`、`stage-d6-candidate-settings-focused/` 90pass／0skips、`stage-d6-y05-first-full-matrix/` fresh／cached／disk 完整對帳：Waler catalogue16→16、74角撐／74連接，全部正式構件及來源候選／messages／Review／completion一致；37個World及32個state差異均逐項分類為runtime上下文、已拒絕pair檢查履歷及模板generation。舊檔缺值不補零。`stage-d6-waler-and-gui/` 87/88，原人工單來源圍令重播失敗另保留，不當成整體Gate B通過。）

4.4 的後續確認：使用者已同意初次也設定並保存可靠未採用 Waler 候選的一般 0／100 mm 分區。實作沿現有新來源 eligibility、catalogue、普通 assignments／center_elevations；同步驗正式／catalogue 去重、catalogue 多解、manual／排除／requires-review、foreign owner、非新來源、舊檔缺值及清除設定不補零。不解除來源競爭、不新增正式構件／連接／Project／Solver；更新 runtime 初始 policy 隔離舊 cache，不增 schema、不擴其他角色初次對象。此新增契約需另建 focused 及新版本 fresh→cached／disk 證據，原失敗資料不改。

## 5. E：模板、生命週期與目前性

- [ ] 5.1 調整模板 T1／T5 的幾何資格與採用保護接點，保留完整清冊／獨立性／唯一重綁、正常 miss 與適用後當地失敗。同步測僅增加 protected／確認／保存紀錄、實際 manual choice 不同、第一處失敗／後處成功、多組原子重綁及共享端板。驗收：前者不改工程答案，後者依真實決策處理，不全關模板、不改 T2–T8 安全資格。（D5；T1／T5／T7）
- [ ] 5.2 依 T7 對模板／完整 oracle 做原總預算及 kernel calls 對帳，另驗相同 inputs 跨生命週期的完整一致。驗收：0.5／12 mm 邊界及 1 ULP 反例保留，cuts／工程選項／candidate points／catalogue 不漂移，未執行重型分析如實記錄；不能用 oracle 預算容許保存恢復差異。（D5；T7、core R10）
- [ ] 5.3 更新既有 runtime policy／cache guard 及來源／prepared freshness 接線，驗 stale／無 guard cache、來源修改、settings／高程／authority／scope／activity 變動、nested mutation、1 ULP、foreign owner、abort／retry；包含 plan 後設定、Body 或宿主變更的過期採用拒絕，以及 retry 不沿用舊 operation。驗收：舊 cache 隔離重建、舊 operation 全失效，完整 live World／settings／confirmations／revision／Project 不被失敗修改；不新增跨 operation cache 或雙圍令指紋減重。（D5／D6.1；scope R6、core R8／R10）
- [ ] 5.4 在 4.1–4.3、5.1–5.3 完成後，完成 Y1A 52 支逐身分 fresh→確認→cached Resume／disk Resume，核對 Body／Terminal／Ownership、來源／candidate points／catalogue、設定、完整確認及 completion。補真實高程／geometry／target／relationship 變動反例。驗收：原完整初始化確認斷言通過；舊版工程內容真的不同仍撤確認，不複製簽章或刪欄位，CD52C 只是代表而非替代全量對帳。（原 4.4；D4／D5；visible R6、core R10）
- [ ] 5.5 完成四份當前正式素材與 synthetic source-class 的 lifecycle matrix：初辨、普通重建／同值提交、cached／disk Resume、exclude／restore、人工保護、changed-content recovery、Completed Open／Save。相同有效 inputs 的 cache hit／miss 及提交後有效設定／World／Review 一致性按 D4 核對；changed-content 仍驗原重新匹配／確認，Completed 只驗不重辨識。驗收：按唯一工程身分逐項對完整 World／Review／state／diagnostics／completion，僅列明 runtime／display 差異；改過角撐再還原宿主使用當前關係，不復活歷史 host。由本項單一修正 Y05 六筆錯誤／兩列來源 Review 差異（2026-12-10 決定為恢復一致性 bug：恢復後須重現 fresh 的相同診斷與 blocking，不改診斷粒度或來源排除政策），初始化案 A0d 引用同版本證據。（原 5.4；D4／D6／D6.1；core R9／R10、G5）

**Stop Gate B：保護與生命週期**

D／E 必須證明原人工決策、分區／型式／高程、同版本有效確認、全部來源與真正 blocker 保留，模板不成另一條保存算法，stale／abort 均 fail-closed。不能只看 52／76 支或跳過整份 Review／debug。需 schema、新工程政策或既有合法結果退化時停止具體 gate，回報案例再討論。

## 6. F：正式退役、完整回歸與交接

- [ ] 6.1 Gate A／B 通過後將所有正式入口切到統一核心，刪除或使舊 recognizer／protected rescue／near-terminal／legacy refinement 不再存在於正式 call graph；相容性 reader 只解碼／驗唯一對應。驗收：靜態 caller／AST 清查與全入口故障注入皆證明舊算法零呼叫，不能只改名、複製或留 public 開關。（D6；scope R6、core R8）
- [ ] 6.2 最終清查 B–E 已同步遷移的內部 route 斷言，保持原工程、來源、人工、token及完整 atomicity assertions；對 metadata 故障驗具名缺項／abort 與 live 保護。驗收：最近 scope／route／restore、原 Y1A 初始化、canonical／finite support／Ownership／body-group／模板／repair／elevation／confirmation／source-exclusion 及 module boundary tests 通過，無刪測試或降低 assertion。（D6；core R9／R10）
- [ ] 6.3 執行最終完整 workflow／真實 Tk GUI／相關非角撐回歸、序列化與完整輸出對帳；量測正常完整成本及模板 calls，profiling 另列。驗收：無未解 regression，無來源／工程／確認退化，效能實際狀態如實列出，不宣稱本案已完成 Y05 指紋加速。（D6；core R9、T7、G5）
- [ ] 6.4 實作及驗收通過後只更新 Architecture／Workflow／Domain §4.9 的角撐雙軌、身分及保護描述；保留數值與 Solver 政策。驗收：長期文件符合實作，無無關重構／來源或其他 change 修改；對既有 main spec 的 Purpose 歷史敘述列交接提醒，不在此自動 sync。（Architecture Alignment）
- [ ] 6.5 執行本案 OpenSpec implementation verification、strict validation 與範圍 review，交付 requirement→implementation→test 對照、未決／限制及 B 退役證據。驗收：所有 delta 有證據、Stop Gate A／B／C 通過；僅 planning strict 通過不能代替實作完成，不自動 sync／archive。（D6；core R8–R10）
- [ ] 6.6 將驗收結果與新程式／素材 hashes 交還 Y05 效能案，列明其 A0 原完整測試及 A0b 已通過與否、需重新建立的同版本五次基線。兩案可引用同版本 manifest／三相完整快照及 W3 當前還原 public fixture，但 F 正式接線後須補產品入口證據；初始化／pair 再變動須重跑，不能共用過期結果或完成度。驗收：保留已完成 Beam A0c，先完成本案再核對 Y05 A0d／新基線／B–E，不等待其指紋優化；不把舊兩次前測混用、不在本案重複做初始化／指紋優化、不自行勾選或修改另一個 change 的 tasks。（proposal Impact、D6／D6.1）

**Stop Gate C：B 的退役完成**

所有既有來源與正式入口已遷移，舊辨識不可由產品到達，reader 不藏舊幾何，完整回歸與 implementation verification 通過，才可宣告本案完成。只修普通保存資料分流、只通過 Y1A 或只讓函式名稱不含 legacy 均不足。本次 Planning 不改原 7 項完成狀態；新增及尚未完成 implementation tasks 全維持未勾選。
