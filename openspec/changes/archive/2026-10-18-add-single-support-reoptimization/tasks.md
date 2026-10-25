# 單支支撐重算實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「前置依賴與決策邊界」、下方「實作前閱讀」及 task 1.1。規劃產物完整不代表前置功能已完成。
- **P1 實作前閱讀**：只讀目前 task group 所列 Decision／Requirement，再依任務指定模組與測試工作。
- **P2 需要時再讀**：design「程式證據」「風險與取捨」；Waler、DXF recognition、同高程連接與不相關重構可先跳過。

## 實作前閱讀

下表 single 指 [single-support-reoptimization/spec.md](specs/single-support-reoptimization/spec.md)，adjacency 指 [support-adjacency/spec.md](specs/support-adjacency/spec.md)。每組均需遵守 proposal 的 In Scope／Out of Scope，不以 task 覆寫已確認規格。

| 任務組 | Proposal 段落 | Design 決策 | 直接相關 Requirement |
| --- | --- | --- | --- |
| 1 前置基線 | 前置依賴與決策邊界 | D4～D6、程式證據 | single「採用只替換目標並更新衍生資訊」「局部檢核不得冒充完整分區最佳解」 |
| 2 輸入及鄰支 | 主要流程 1～2、不變事項 | D1 | adjacency 全三條；single「只重算指定支撐或完整雙路單位」 |
| 3 搜尋與前五名 | 主要流程 3～4 | D2 | single 候選、500 mm、排序、數量四條 |
| 4 套用交易 | 主要流程 5～6 | D3～D5 | single 快照、只替換目標、局部與完整分區分離 |
| 5 操作對話框 | 現況與目標、主要流程 | D3～D4 | single「方案必須先暫存預覽再明確套用」及 stale／零結果 |
| 6 成果顯示與不持久化邊界 | Impact、不變事項 | D5～D6 | single「局部檢核不保存且沿用既有成果保存契約」 |
| 7 文件與最終驗證 | 全文範圍及前置依賴 | 全部，重點 D2／D5／D6 | 兩份 delta 的全部 scenarios |

## 1. 前置基線與整合資格

- [x] 1.1 在 apply 起始核對兩個已完成前置的目前整合基線：`simplify-support-projected-spacing` 已封存於 `archive/2026-10-18-simplify-support-projected-spacing`，25/25，提供 certified `support.evaluate_support_unit_pair()`／`support_projection_numeric.compare_projected_spacing()` 與 projected-spacing-v1 完整 producer；`scope-engineering-result-invalidation` 已封存於 `archive/2026-10-18-scope-engineering-result-invalidation`，34/34，提供 `result_lifecycle.py`、`engineering_result_changes.py`、`member_result_rename.py` 與 Main 的 partial／origins／applicability／rename／全取消及兩類 cache 全清空。驗證：核對 archive tasks 與 `tmp/scope_engineering_result_invalidation/verification.json`（26 requirements／80 scenarios、158 Solver 回歸及5項GUI通過），確認工作樹仍提供所需 contracts；記錄全套2,229項的既有1個DXF mappingproxy deepcopy error／8 skip，不稱全綠、不在本 change 修復。前置完成阻擋已解除；只有目前 contract 缺失或新相依回歸才停止，不再以過時2/34阻擋。此任務在 apply 核對完成後才勾選，不以本次規劃狀態更新代替執行。（D2～D6；single 局部／完整分區分離與 runtime）
- [x] 1.2 在前置完成的基線，保存普通、shared、RequiredJoints 原 local retained signatures／score／cache keys 的可重現比較資料，重用現有 fixtures、不另存大型 Project 副本。驗證：`test_support_projected_spacing`、`test_support_candidate_cache_key`、`test_support_required_joints` 與 `test_optimize_support_zone` 相關基線通過；新增必要比較用測試資料只描述本功能會提取的 local helper。（D2；single 先保留一百）

## 2. 目標輸入與已勾最近鄰支

- [x] 2.1 在 Application input builder／新 `optimize_single_support.py` 定義 immutable request、target／shared IDs、source container、geometry 與 baseline；可列出部分成果中缺少的目標，不建立跨區／未分區獨立求解。驗證：新增 headless tests 覆蓋目標缺失、未勾、非空 Zoning、無成果容器、shared 兩支 own-context，以及同區多個成果容器時須明確選擇／取消不啟動、不取第一個。（D1；single 只重算指定支撐）
- [x] 2.2 在 `project_results.py` 集中逐支勾選來源查詢並讓 Main 既有顯示重用同一 fallback 語意；保留各 result identity，不任選重複來源。驗證：測試 `support_visibility`、item `visible` fallback、零／一／多個來源與舊畫面行為無變。（D1；adjacency 不任意挑選）
- [x] 2.3 用既有完整 geometry order／frame，加上獨立 selected-unit contract 建立前後最近已勾鄰支；只對選中兩側做來源唯一檢查。驗證：A、未勾 B、已勾 C 的 A↔C、只取最近、邊緣、全部隱藏、較遠多選不阻擋、row／法向量反向不改 pair set、跨區排除；原 full-zone A↔B／B↔C 測試仍通過。（D1；adjacency 已勾集合）
- [x] 2.4 建立鄰支 actual physical facts：shared 代表位置不變但只取已勾 lanes，兩 lane 都勾時驗共同布局；finite invalid／零 Jack 與壞資料區分。驗證：shared 單 lane 勾選、矛盾布局拒絕、零 Jack 不再跨越、malformed／nonfinite 拒絕、普通／shared 各 lane world-center 投影測試。（D1；adjacency 實體比較範圍）

## 3. 沿用候選管線、spacing 篩選及前五名

- [x] 3.1 由 `optimize_support_zone.py` 提取最小 local Phase1 協調 helper，重用同一 policy、cache key、clone／required refresh、generator 與 shared signature assembly；不改 `support.py` 的 DP／beam 政策。驗證：task 1.2 的 signatures／score／cache keys 比較一致，原完整 zone 求解、required 與 shared regression 通過。（D2；single 先保留一百）
- [x] 3.2 實作 `OptimizeSingleSupport`：只產生目標 member 各最多 100 個 retained candidates、拒絕 invalid fallback、shared 取共同完整排列，再進行新鄰支 spacing filter。驗證：spy／fixture 證明 spacing 只在 retention 後發生、兩 lane 交集不取聯集、required 路徑沿原 preflight、沒有為不足五個擴搜或執行 Phase2。（D2；single 先保留一百）
- [x] 3.3 重用 certified pair evaluator 比較兩側全部 Cartesian physical Jack pairs；維持 cancellation checkpoints 與 numeric-unresolved 整次失敗。驗證：499.9／500／500.1 mm、起點錯開、跨區、1×2、2×2、shared 8 pairs、單／雙側／無側與 unresolved 全部保留正式 state 的測試。（D2；single 全部 Jack 配對）
- [x] 3.4 按 `(anchor score, ordered signature)` 穩定排序去重、最多五個；產生篩選與數量 diagnostics。驗證：整區材料比例不重排、selected shared lane score、相同 multiset 不同順序、重複 signature、同分穩定、原方案可入列、0／1／3／5 個輸出及不宣稱無解。（D2；single 排序、數量）
- [x] 3.5 將正常 Solver adoption 的 local cache updates 保持為 staged outcome，永不 cache spacing-filtered Top 5 或局部檢核報告；沿前置 D6，已接受工程修改有成果 effects 時兩類 cache 全清空、全部快照失效，不保留相容 entries、不由舊 staged outcome 補回，不新增 scoped cache／rekey／alias。驗證：正常換鄰支／勾選可重用未失效的原 local pool但重算 pairs；Run、取消、零結果、numeric failure、no-op 不寫正式 cache；全失效後 completion／Apply 不能補回，無 effects 修改沿既有不清空政策。（D2～D3；single 暫存、快照與 runtime）

## 4. Baseline、原子替換及評估範圍

- [x] 4.1 建立 D3 semantic baseline 與 Apply 前重建／驗證，納入 target／partner config、完整幾何、使用者明選來源容器、target 原布局、同區已勾來源與所選鄰支布局；從目前 state staging。驗證：必要接點 side-only、partner／Zoning 變更、鄰支改方案、中間 B 新勾選、target 原布局變更均拒絕；registry 仍有效的無關正常成果更新不被覆寫或誤擋，但任何已接受且有成果 effects 的工程修改仍全量撤銷本次資格，不能按相依範圍豁免。（D3；single 套用前確認快照）
- [x] 4.2 在 `project_results.py`／現有 transaction adopter 建立 single-support replacement outcome，只補回／替換 target 或完整兩 lane，準備既有摘要／保存投影／時間／dirty／正常 adoption cache references 再 commit；只將新布局、既有 `support_plan_origins=automatic`、時間、optimization applicability 失效及適用的完整工程摘要納入正式保存，局部 report 不進 outcome。驗證：其他布局／來源／visibility 不變、已有 target 勾選沿用、缺失 target 預設勾選、shared 原子新增、來源標自動、材料兩份；payload 無本次勾選局部範圍的鄰支／pairs／minimum／篩選數量、無新 metadata，既有完整工程摘要的 pairs／minimum 仍依 D5 保存。（D4～D6；single 採用只替換目標及不保存局部檢核）
- [x] 4.3 支援 canonical no-op；提交前解析／summary／serialization failure 全部保留舊 state，提交後 projection failure 保留完整新 state 並鎖 mutation。驗證：no-op 時間／來源／dirty／cache／metadata 不變、兩種 failure injection 與 shared 同步中斷不產生部分成果。（D4；single 採用只替換目標）
- [x] 4.4 完整成果用原 full-zone adjacency 重評衍生總分／材料比例／spacing；partial 沿前置 contract 標缺失及整區不適用，changed Apply 撤銷舊搜尋最優／穩定結論。驗證：局部 A↔C 合格但完整 A↔B 違規仍允許套用且分開標示、補 S2 仍缺 S4、補齊不偽造全域最優、不重搜／不改其他 pieces。（D5；single 局部不得冒充完整最佳解）

## 5. 操作對話框與背景生命週期

- [x] 5.1 在 `main.py`「工程配置 → 支撐」context toolbar 增加獨立 `single_support_solver` action「單支支撐重算」，與既有「支撐配置」並列，直接啟動目標／來源選擇及單支流程；不要加入既有 Solver／Editor 或分析結果操作。依前置模態 preflight 提交表格編輯，不暗套用 Jack／RequiredJoints 草稿；共享群組明示兩支 IDs。驗證：toolbar tests 斷言工程配置支撐頁同時顯示兩按鈕、分別路由單支與原整組 callback，新按鈕在其他 workspace／子頁（含殘留 current_table=struts）隱藏、圍令原兩按鈕不變；入口可選缺少成果成員，取消／驗證失敗不建立 handle，鄰支勾選來源仍取正式分析結果。（D1、D3；single 只重算指定支撐）
- [x] 5.2 新增 `single_support_solver_dialog.py`，使用既有 thread bridge／modal lifecycle，候選表格與內嵌預覽顯示方案、score、Jack／接點、鄰支與檢核 scope；Run 不自動 Apply。驗證：完成、切換候選及取消僅變 Dialog，主 result／preview／時間／dirty／cache 不變；0 個停用 Apply，1～5 個可選一個。（D3；single 暫存預覽、數量）
- [x] 5.3 在 registry 增加新 operation kind，沿前置全量 barrier→commit→notify 與 CAD／execution identity／stale completion／mutation guard，Apply 亦檢查資格；不新增 scoped registry、相依取消或部分 cache 保留，維持 running close policy。驗證：有成果 effects 的任何工程修改使本次快照一併 stale、全部 running workers 取消、兩類 cache 全空，舊 progress／completion／Apply 無正式副作用；無 effects 不取消／清空並沿模態序列化，CAD ACK unresolved、projection-stale、重複 Run 及關閉測試通過。（D2～D3；single 套用前快照與 runtime）
- [x] 5.4 將唯一選中候選傳入 D4 outcome 並關閉 session，未採用選項丟棄；錯誤保留可辨識狀態。驗證：雙路更新一次、stale 提示重算、關閉不回滾較新 state、changed／no-op 分別對應正式 refresh 政策。（D3～D4；single 暫存與採用）

## 6. 成果顯示與局部資料不持久化

依使用者決定 A，原 6.1～6.3 的局部證據 producer／格式驗證／rename 轉移任務刪除；不建立替代持久化流程。不保存的驗證併入 4.2、7.2。

- [x] 6.4 更新成果詳細資訊與材料摘要的狀態顯示：局部 IDs／全部 pairs／minimum／no_neighbor／no_actual_jack_pairs 僅在 Dialog，成果區沿既有完整工程／搜尋 applicability，套用後可提示局部明細未保存、不恢復局部報告；不新增 Excel／DXF 欄位或局部文字標示。驗證：只計正式已勾布局、shared 材料兩份、partial／完整但 invalid 狀態與本輪 Dialog 局部通過可區分，套用／重開不顯示已保存局部結果，既有匯出內容契約維持。（D5～D6；single 局部／完整與不保存局部檢核）

## 7. 文件、回歸與 OpenSpec implementation verification

- [x] 7.1 功能驗證後更新 `docs/ARCHITECTURE.md` 的新 use case owner、`DOMAIN.md` 的局部勾選鄰接適用範圍、`SOLVER.md` 的先 100 後篩與非全域保證、`WORKFLOW.md` 的 Run／Apply／保存，以及 README 入口。驗證：文件描述已實作行為且符合兩份 delta，不提前改長期真相、不改工程數值。（D1～D6；proposal Impact）
- [x] 7.2 執行新增單支 use case／adoption／Dialog／既有保存相容性測試與既有 `test_solver_input_builder`、`test_support_candidate_cache_key`、`test_optimize_support_zone`、`test_support_adjacency_geometry`、`test_support_adjacency_phase2`、`test_support_projected_spacing`、`test_support_required_joints`、`test_plan_editing`、`test_project_results`、`test_project_persistence`、`test_excel_result_export`、`test_dxf_result_export`；再跑 `tests/test_application_domain_boundaries.py`。驗證：payload 沒有本次勾選局部範圍的 report／鄰支／pairs／minimum／篩選數量或未採用候選，Save／Open／匯出不呼叫 Solver／局部 evaluator、舊檔與既有完整摘要（含其 pairs／minimum）原樣；相關 suites 全通過、原 candidate signatures／score／keys 未變，任何環境 skip 明列，不以刪測試或弱化 assertions 通過。（全部 requirements）
- [x] 7.3 在可用 Windows／Tk 環境做端到端：從「工程配置 → 支撐」既有按鈕取得整組結果→修改一支設定並保留其他成果→回同工具列點「單支支撐重算」→切換五個內候選→套用一個→保存／重開／匯出。另分別以 Y1A／H1 的人工配置作為已勾鄰支，指定其中一支重算，記錄實際前五名（不足照實）的 ordered pieces／單支 score、篩選前候選數／淘汰數／唯一合法數／輸出數及套用後完整分區檢核結果，確認鄰支人工布局保留；紀錄屬驗收交付，不將局部 report 寫入 Project。再試頁籤顯隱、取消、多選鄰支、多成果容器明選、邊緣、雙路及局部／完整 verdict 不同案例。驗證：兩個獨立入口維持、局部明細套用後丟棄、保存／重開不恢復，留下實際結果及限制；環境無法執行時不標完成。（D1、D3～D6；全部使用者流程）
- [x] 7.4 執行本 change 的 OpenSpec implementation verification，逐項對照 proposal scope、兩份 spec scenarios、design 及 tasks，再執行 `openspec validate add-single-support-reoptimization --strict` 與適當全套 regression。驗證：無未解 correctness／coverage 問題、required checks 通過、所有未完成／限制如實列出，未符合前不 archive 或宣稱功能完成。（全部 requirements）

## Apply verification record

- Prerequisites: archived 25/25 and 34/34; contracts present. Baseline: 114 tests passed, 1 skipped (115 total) (Tk environment). See `tmp/add_single_support_reoptimization/preflight.json` and `baseline-confirmed.log`.
- Input/checked-context selection: 25 tests passed (`test_single_support_input`, `test_project_results`). Local candidate fixtures remain unchanged.

- Required regression: 323 tests, 322 passed / 1 Tk skip in sandbox; `required-regression-final.log`.
- Real Tk acceptance: group entry -> engineering change -> partial -> single entry -> Apply -> Project roundtrip / Excel / DXF verified. Separate Y1A S7 and H1 S8 reconstructed manual-neighbor fixtures each return Top 5; actual ordered pieces, scores, counts and full assessment are in `tmp/add_single_support_reoptimization/y1a_acceptance.json` and `y1a_h1_acceptance.json`. Original supplied customer Project files were unavailable; fixture sources are explicitly recorded.
- Spec review: 13 requirements / 46 scenarios mapped to implementation and test methods in `tmp/add_single_support_reoptimization/verification.json`.

- Final verification: 24/24 tasks; 13 requirements / 46 scenarios. Real Tk: 13 distinct cases passed (12-case suite plus named-container follow-up). Latest necessary focused follow-ups: 37/37 and 12/12. Full repository initial run: 2,304 tests, 2,274 pass / 8 failures / 4 errors / 18 skips; two own harness/test issues fixed and rerun passed, remaining 10 DXF issues all independently reproduced using preapply Main without loading single-support modules (7 failures / 3 errors). Detailed evidence: `tmp/add_single_support_reoptimization/verification.md` and `verification.json`. No unrelated DXF fixes, archive, main-spec sync or Git state changes.
