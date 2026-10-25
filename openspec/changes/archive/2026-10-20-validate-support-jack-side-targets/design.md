# 斷點側別與目標區域的共用驗證設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「以純設定規則區分方向錯誤與布局工程判斷」、D2「沿用唯一有效柱位投影」、D3「共用基本驗證及自動預檢」。
- **P1 實作前閱讀**：D4「錯誤、狀態及相容性」與「Architecture Alignment」；行為驗收見 [必要接點 delta](specs/support-required-joints/spec.md) 及 [共用驗證 delta](specs/main-project-validation/spec.md)。
- **P2 需要時再讀**：「風險與取捨」「驗證策略」；碰到 shared 或人工 Editor 時才讀 `support_result_contract.py`／`plan_editing.py` 對應段落。可先跳過 GA、beam、DP、匯出及 DXF 實作。

## 方案摘要

`正式 rows → 已解析的支撐設定／有效柱位 → Domain 純方向判定 → 基本驗證錯誤或自動預檢 issue`。

共用的是方向判定及柱位來源，不合併四個 UI 流程。基本驗證不呼叫 Solver builder，避免 `builder → require_valid_project → validator → builder` 遞迴。

## 決策對照

| Decision | 對應可驗收行為 | 實作任務 |
|---|---|---|
| D1 | 必要接點 delta「斷點側別與目標區域不得方向矛盾」「設定方向檢查不得改判人工或歷史布局」 | tasks §1、§5 |
| D2 | 同一 Requirement 的 shared／柱位邊界；共用驗證的非法來源情境 | tasks §2 |
| D3 | 共用驗證「側別方向衝突必須是共用基本資料錯誤」「四個求解入口必須使用相同的設定方向驗證」；必要接點自動防禦 | tasks §3、§4 |
| D4 | 共用驗證「方向驗證必須唯讀且只使用已套用設定」及保存／人工相容性 | tasks §3、§5、§6 |

## 現況與限制（Context）

問題動機與使用者決定 B（每槽至少一個存在目標符合）的產品決策見 [proposal.md](proposal.md)「快速摘要」「現況與目標」。已查核的實作如下：

- `ProjectDataValidator.validate` 目前只分別檢查 canonical Jack 設定與 RequiredJoints 格式／長度，沒有兩者交叉判斷。
- Main 的單支／全部圍令及分區支撐呼叫 `validate_data()`；單支支撐透過 `SingleSupportInputBuilder` → `require_valid_project` 使用相同 validator。公開 Support／Waler builders 也使用此 gate。
- `ProjectSolverReadiness.check` 透過 builder 取得分區／目標準備資訊；它不能反向成為基本驗證的資料來源。
- `SupportInputBuilder._build_configs` 將柱位 round 成整數，shared 透過 `merge_support_pile_centers` 形成聯集。`support_result_contract.effective_support_pile_centers` 已提供同等、無幾何／目標 gate 的投影；merge 目前用既有 `SUPPORT_STATION_DEDUP_TOLERANCE_MM=1.0`，不可另訂容差。
- `support.preflight_required_joints` 已由兩種支撐 use case 在 cache／搜尋前呼叫，適合加入防禦；它目前只檢查算術及無條件禁區。
- `evaluate_required_joints` 是實際 pieces 的工程 evaluator，跨區目前產生 not_applicable。人工初始化／重算／確認部分路徑也共用全案基本驗證，因此新的設定錯誤自然要求先修正，但不應寫入歷史布局 verdict。
- 對話中的記憶體重現確認 S5 5000／inside、目標 `[2]` 可通過基本驗證、readiness 及兩種預檢；先前聚焦的 20 項測試通過。這是現況證據，不是本次尚未實作功能的測試結果。

### 前置唯讀確認（使用者 R1）

`add-single-support-reoptimization` 已 apply 並封存於 `openspec/changes/archive/2026-10-18-add-single-support-reoptimization/`；其 `tasks.md` 全部 24 項已完成，附有 Apply verification record。現有 code path 為 `main.py::_open_single_support_solver` → `application/single_support_input.py::SingleSupportInputBuilder.build` → `preflight_single_support` → `application/optimize_single_support.py::OptimizeSingleSupport.execute`；完整檔案均位於 `bracing_optimizer/`（Main 除外）。`tests/test_optimize_single_support.py` 也已存在，含目標預檢與必要斷點預檢測試。此次只核對檔案、呼叫及封存記錄，不代表重跑或重新驗證該 change 的全部功能。單支相關任務無需附加「前置完成後執行」條件。

## 設計目標與非目標（Goals / Non-Goals）

目標是讓設定判定只有一份、原始槽位及該槽全部存在目標可追溯，並在基本驗證及直接 use case 中一致拒絕。以無副作用投影重用現有資料；不引入統一 Solver 框架、持久化 issue 型別或新設定 UI。

## 決策（Decisions）

### D1：以純設定規則區分方向錯誤與布局工程判斷

在 Domain `support_required_joints.py` 新增小型純 helper，例如 `validate_required_joint_target_directions(settings, target_regions, pile_centers)`，回傳 immutable conflict facts。輸入為格式已合法的三槽、完整 canonical target multiset 及正式整數有效柱位；不讀 Project rows、UI 或 algorithms。

重用 `local_jack_region(r, pile_centers)`，由完整 target multiset 篩出 `1 <= t <= len(pile_centers)+1` 的存在目標集合 E（保留原順序與重複）。逐槽獨立判斷：E 為空、any 或空槽不產生方向 conflict；inside 至少一個 `t<=c`、outside 至少一個 `t>=c` 即通過。只有 E 非空且 inside 的全部 `t>c`，或 outside 的全部 `t<c` 時，才為該槽回傳一筆 conflict。三槽之間仍為 AND，各槽可由不同存在目標滿足；單 Jack 與先前判定相同。同區全構件精確側別、算術及禁區不因本方向 gate 放寬。

facts 以槽為單位，至少包含 `slot_index`、`required_position`、`side`、`cut_region`、`existing_targets`；其中 `existing_targets` 是不可變 `(target_index, target_region)` 序列，列出該槽所有存在目標並保留重複及原項次，供追溯而非逐項報錯。移除每筆 conflict 頂層的單一 `target_index`／`target_region`。每槽最多一筆，按 slot index 穩定排序，不按 r 重新配對；支撐 ID 與列號由 Application 補上。例：第 1 區／inside、targets `[2,2]` 只產生一筆 facts，內含兩個第 2 區目標；第 2 區／inside、targets `[1,3]` 不產生 conflict。

它屬輸入設定一致性規則，與既有 Engineering Hard Constraint／Solver Preference 分開。不修改 `evaluate_required_joints`、layout issue 列表、score 或人工 target 自由度。拒絕槽內「所有目標都須方向符合」的舊提案規則，以及把跨區 Jack 全部改成工程 invalid：前者違反使用者決定 B，後者還會改變人工及歷史 verdict。

### D2：沿用唯一有效柱位投影

`support_result_contract.py` 的 `effective_support_pile_centers`／`merge_support_pile_centers` 為現有 Application 投影 owner。讓基本驗證與 Support input preparation 重用此投影，保留普通支撐 own rounding、shared 聯集及既有 <=1 mm 去重，避免在 UI 或 validator 重寫一份相似演算法。只調整必要呼叫點；不搬移整個 result contract 或其他歷史責任。

validator 在既有逐列格式／長度、Jack／斷點解析及群組基本檢查之後，建立可安全判定的 readonly typed Strut 子集，可沿用 `ProjectRowMapper.strut`，不呼叫 `to_domain(strict=True)` 來讓一列錯誤吞掉其他列，也不呼叫 `build_one`／`build_zone`。普通支撐互不影響。shared 僅在兩 member 的柱位、方向引用、長度／範圍及既有 group 前置資訊可用時投影；缺任一 member 或必要來源非法，保留原問題並略過該群組的新衍生判斷，不以單 lane own 柱位代替聯集。

重用 helper 不表示對本規則新增幾何搜尋 gate；已通過既有幾何條件的 group 必須與 solver effective piles 完全一致。對稱的 shared 列順序、缺柱 lane、rounding 及去重等號須有測試。若既有 helper 的 import 位置造成循環，只將這兩個純投影函式及所需既有常數移至小型 Application owner，原位置維持 delegation；不可新增 Domain→Application／Algorithms→Application 依賴。

### D3：共用基本驗證及自動預檢

`ProjectDataValidator` 將每槽的 Domain facts 投影為一筆 `ValidationIssue(severity='error', table='struts', row_index=..., field='RequiredJoints')`；沿現有標紅與錯誤訊息框，不新增設定自動提交。訊息列出該槽全部存在目標區域、保留重複，不逐目標項次報錯。雙 Jack 訊息示例：`支撐 S5：斷點 1（2000 mm，第 1 區）設定以內，但目標第 2、2 區皆位於斷點後方，設定衝突。` 單 Jack 示例如 `斷點 1（5000 mm，第 1 區）設定以內，但目標第 2 區位於斷點後方`；outside 錯誤對稱描述為「皆位於斷點前方」。

四個 GUI 入口及公開 builders 沿現有全案基本 gate 生效，不重構 `validate_data()` 或新增相同 UI 流程。這也意味無關支撐的正式設定錯誤會阻擋圍令計算，與既有全案基本驗證範圍一致。`ProjectSolverReadiness` 不新增同一份方向公式；既有不存在目標／未分區／無料長等仍維持原等級。

`support.preflight_required_joints` 在建立算術可達集合前呼叫同一 Domain helper，回傳獨立 `SupportValidationIssue` code，例如 `REQUIRED_JOINT_SIDE_TARGET_CONFLICT`，補 support_id。只有 own 三槽產生 own 側別 issue；shared 聯集的其他必要位置仍按原算術流程處理。兩個 use case 逐 target config 呼叫，涵蓋全部 shared lanes，不把固定鄰支當成新的自動求解目標。

整體 `OptimizeSupportZone` 對此 code 產生 `search_status='validation_failed'`、`search_stage='PREFLIGHT'`、`phase2_executed=False` 及 facts，保留既有算術／禁區 issue 的結果分類；單支維持既有 ValueError 錯誤通道。兩者在候選池／cache lookup 前拒絕，不能用 warm cache 放行。這是候選使用前 gate，不修改 cache key、seed、候選數或保留順序。

### D4：錯誤、狀態及相容性

只依已套用設定判定，每個失敗槽位只回報一筆錯誤，順序按支撐 row／slot；該槽全部存在目標在 facts／訊息中保持原順序與重複。新增 conflict facts 不寫入 `SupportPlan.validation_issues` 的持久化工程 issue；因此無須擴張 serializer 的合法 layout codes 或 Project schema。

Save／Open 不新增 `ProjectDataValidator` gate。舊檔仍可載入、檢視、保存與修改；在新驗證或既有需要全案有效資料的入口才要求修正。純實際布局 evaluator 的同區／跨區語意不變。人工 Editor 的現有 `require_valid_project` 路徑也會拒絕錯誤設定，不另做豁免；方向相符且資料合法時，人工離開自動 target 仍依原工程規則評估及確認保存。

所有驗證與預檢失敗不提交 result／cache／dirty，不改歷史 score、來源、visibility 或計算時間。若驗證前使用者明確採用一般編輯，其既有 invalidation／dirty effects 屬先前編輯交易，不能誤稱由驗證撤銷。

## Architecture Alignment

沿用現有架構。Presentation → Application → Domain；Algorithms → Domain。Domain 擁有方向公式及 facts；Application 擁有 row 解析、有效柱位、錯誤定位及操作結果；Algorithms 只用 typed config 做預檢並委派同一 Domain 規則。Infrastructure 的持久化語意不變。

Single source of truth：正式 rows 由 `ProjectDataModel` 擁有；local region 由 `local_jack_region` 定義；有效柱位由 D2 共用投影取得；新方向判斷由 D1 唯一 helper 定義。無第二份 UI 公式，不從舊成果反推輸入、不解析中文錯誤文字決定 gate。

## 風險與取捨（Risks / Trade-offs）

- **全案基本 gate 影響圍令及人工入口** → proposal 明示此相容性變更；以四入口及既有人工 gate 測試確認，不偷偷縮小範圍。
- **shared own 柱位與有效聯集不同造成誤報** → 共用投影，測缺柱 lane、列反序、rounded 近鄰及去重邊界。
- **遞迴 builder 或一個非法 row 中斷整案檢查** → 只用無 gate 的投影，逐列保存可判定 context，測「一列非法、另一列衝突」。
- **把方向通過誤當精確可解** → 同區沿原 full-piece endpoint、算術及禁區規則；`any`、空設定與方向相符案例須維持原候選結果。
- **舊測試使用矛盾設定建立人工案例** → 純 evaluator 測試保留原斷言；需要 Project gate 的案例明確測設定拒絕或改用方向相符輸入，不刪除工程 invalid 能力測試。

## 相容性與部署（Migration Plan）

無資料 migration、schema 或新依賴。完成並驗證後部署新驗證；既有輸入不自動修正。若回退程式版本，回到先前較寬鬆的設定驗證，檔案與成果無轉換需求。只在實作完成後更新 `docs/DOMAIN.md` §4.7.1、`docs/SOLVER.md` §4.8 與 `docs/WORKFLOW.md` 的共用驗證段；架構原則不變，不預先改長期真相。

## 驗證策略

先跑 Domain 判定表及有效柱位投影測試，再跑 validator／main 呈現，之後驗證四 GUI 入口／公開 builders 與兩 use case warm-cache 防繞過。以 spies 證明不呼叫候選池、生成或 Phase 2；以 deepcopy 證明無狀態修改。

回歸既有 `test_support_required_joints`、`test_optimize_single_support`、`test_optimize_support_zone`、`test_solver_input_builder`、`test_project_validation_rules`、`test_project_solver_readiness`、`test_main_project_validation`、人工／持久化與 Waler 相關測試；邊界測 `test_application_domain_boundaries`／`test_presentation_module_boundaries`。維持無設定與合法設定的原分數／候選 deterministic 基線，最後做全套 unittest 及 OpenSpec implementation verification。
