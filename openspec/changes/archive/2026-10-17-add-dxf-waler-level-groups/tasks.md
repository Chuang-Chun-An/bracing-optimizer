# 實作任務

## 實作前閱讀

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要／範圍與相容性／限制與後續介面」；[design.md](design.md) D1～D3；下表中本次 task group 對應的 Requirements。
- **P1 實作前閱讀**：每組開始前對照下表；先完成該組 focused tests，再進入下一組。Tasks 是本提案的實作清單；本次 apply 授權與驗證見下方紀錄。
- **P2 需要時再讀**：`docs/ARCHITECTURE.md` 的 DXF 邊界；`docs/WORKFLOW.md` §5；HATCH／overlap／visibility 主規格的相關區段。高程、Solver 搜尋、Jack 及其他 active changes 可先跳過。

已完成的規劃修正階段：該輪只執行 `openspec validate add-dxf-waler-level-groups --strict` 及其後的唯讀 planning consistency review，不執行以下 implementation tasks、production tests、implementation verification、主規格 sync 或 archive，不修改程式、測試、長期 docs、版本或 assets。該輪 readiness 以 proposal 的 Planning status 為準。2026-10-17 使用者已明確授權 apply；以下 checkbox 與末尾 Apply 驗證紀錄追蹤目前實作進度。

下文「分組 spec」為 [dxf-waler-level-groups](specs/dxf-waler-level-groups/spec.md)，「顯示 delta」為 [dxf-review-layer-visibility](specs/dxf-review-layer-visibility/spec.md)。

| Task group | 開始前閱讀 | 對應行為／驗證 |
| --- | --- | --- |
| 1 | Proposal「What Changes／範圍」；Design D1；分組 spec「圍令用途」「既有用途與案例預設」 | 第一層／第二層、legacy 與四份案例映射 |
| 2 | Proposal P0「本次能力邊界」；Design D2 白箱清冊／W* lifecycle；分組 spec「共用辨識與材料」「不同組來源」「先第一層再第二層編號」 | 共用 extraction、所有 destructive consolidation 組內隔離、聯集工程 validation 及現行 model 編號時點 |
| 3 | Proposal「相容性」；Design D3；分組 spec「生命週期」「既有 Review state 結構」「正式 Project 與 Solver 契約」 | token value space、cache／disk、replay、confirmation 與 opaque persistence |
| 4 | Proposal「主要流程」；Design D4 的清單段落；分組 spec「Review 清單」 | formal／unresolved／跨組來源的清單投影 |
| 5 | Proposal「檢視」；Design D4；顯示 delta 全部及主規格未修改 focus／工具 Requirements | 九項開關、summary、命中及視窗工作區 |
| 6 | Proposal 全部 scope；Design D5／Architecture Alignment；上述 specs scenarios | 綜合 regression、邊界與 implementation verification |

## 1. 用途對照與既有預設

- [x] 1.1 在 `dxf_import/layer_roles.py` 建立 pure 用途／工程角色／來源組別對照，以 `waler` 延續第一層、`waler_secondary` 表示第二層；補上 `tests/test_dxf_waler_level_groups.py`，驗證兩組、未知值拒絕、合法 legacy fallback、ignore 不誤歸類及多來源組別集合。（分組 spec「圍令用途」；Design D1）
- [x] 1.2 更新 `dialog.py` 用途選單與 saved classification 還原，更新 `importer.py` 的四份 Y1A／Y29／Y05 預設標籤；測試原圍令全為第一層、已保存第二層優先、其他用途不變及未知檔案安全行為。（分組 spec「既有用途與案例預設」；`test_dxf_input`、`test_dxf_review_settings`）
- [x] 1.3 調整 importer 的用途驗證／selected layer 投影，兩組聯集滿足既有圍令必要性，legacy `waler_layer` 為第一層；focused tests 驗證 second-only、first-only、both、皆空拒絕及非法用途不提交任何候選。（分組 spec「圍令用途」；Design D1）

## 2. 共用擷取、來源整合隔離與聯集工程檢核

- [x] 2.1 共用不遺失 source identity 的 extraction／normalization，將兩組用途導入 canonical `waler` 工程角色；依 Design D2 清冊守住 HATCH equivalent-boundary suppression、LINE connectivity merge、outline／centerline／rail consolidation、source-local envelope／topology 及 final candidate dedup 的 group boundary。規劃並新增 synthetic fixtures 驗證跨組 LINE／outline 不被等價第二層 HATCH 吸收，同組 HATCH evidence 仍依原 recognized／failed／ambiguous／excluded 契約 suppression，來源可追溯且材料／width eligibility／contact-face 門檻不變。（分組 spec「不同組來源」及「跨組等價 HATCH」Scenario；未來 `test_dxf_waler_level_groups`）
- [x] 2.2 保持既有 ID lifecycle，只對 `_make_waler()` enumeration 前的 model-materialization collection 依組別 stable partition；N 包含保留下來的 provisional／blocking models，不包含無 model unresolved／rejected／excluded source 或被吸收非代表來源。未來測試須覆蓋第一層 formal model＋無 model 待修來源＋第二層 model→W1／待修／W2，另有第一層 provisional model時第二層為 W3、第一層全無 model 時第二層為 W1、跨組交錯但各組 ordered facts 不變的 mapping 穩定、Review row reorder 不重編，以及 all-first 原 IDs／rows 等價；不得加入預占號碼、can_import 後才編號或新幾何 tie-break。（分組 spec「圍令編號」；Design D2 白箱 evidence）
- [x] 2.3 補上第二層 HATCH RC 優先於寬度、人工材料覆寫及 replay、原 HATCH boundary suppression、800 mm HATCH 與一般來源原寬度限制的 regression；驗證分組不鎖材料、不改幾何門檻。（分組 spec「共用辨識與材料」；`test_dxf_hatch_waler_recognition`、`test_dxf_material_recognition`）
- [x] 2.4 完成 group-local destructive consolidation 後才將兩組聯集交給既有 duplicate engineering member、重大 overlap、terminal competition、contact-face 及其他工程 validation；以完全平面重疊 synthetic fixture 驗證兩組 identity／組別／定位保留、原 code／severity／blocking 不變，warning-only 不被任意升級，不降 severity、不略過 validation、不任選來源或自動連接。Review／diagnostics 的說明須區分「分組成功」與「尚未提供高程／同高程連接隔離而仍被既有工程規則阻擋」，不得以匯入失敗判定分組失敗。實作階段執行 `python -m unittest tests.test_dxf_waler_level_groups tests.test_dxf_input tests.test_dxf_hatch_waler_recognition tests.test_dxf_material_recognition -v`，保留兩組聯集及 all-first 基線結果。（Proposal P0 能力邊界；分組 spec 對應 overlap Scenario；Design D2／D5）

## 3. DXF 保存、續作與人工決策

- [x] 3.1 更新 `review_workflow.py` 辨識／rebuild／serialize 邊界，讓用途分類與 result snapshot 一致，座標轉換、材料／工程線修改、排除與復原都保留組別；測試第一／第二層 round-trip 及取消／失敗時原 state 不變。（分組 spec「生命週期」；`test_dxf_review_workflow`、`test_dxf_source_exclusion`）
- [x] 3.2 更新 confirmation 的有效分組依據，保持既有 canonical source identity、ReviewItem 投影 key 與 W* display/reference ID 的責任分界及未變第一層 signature 相容；測試改組使該來源確認失效、manual override 依來源重驗、connection 按目前來源與 ID map 重建、W* 重編造成當前 signature 不符時變未確認，禁止直接搬移舊確認或新增 ID-insensitive Waler signature；filter／visibility 不改確認。（分組 spec「生命週期」「圍令編號」；Design D2／D3；未來 `test_dxf_review_confirmation`）
- [x] 3.3 在 cache eligibility、disk rebuild 及 `review_recovery_planner.py` 保留並重驗 `waler_secondary` 用途，不將工程角色等價當成用途等價；測試 same-fingerprint cache／disk 一致、changed-fingerprint requires-review／disabled 及拒絕接受 candidate 時不部分採用。（分組 spec「生命週期」；`test_dxf_review_recovery`、`test_dxf_review_workflow`）
- [x] 3.4 驗證 completed／paused DXF state 隨 Project 保存重開保留組別，兩組仍映射現行 Waler rows，無 DXF state 的 manual／CAD Project 不受影響；補上第一層增減使第二層重新編號時，人工決策／連接依 source identity 安全重建，以及 Append 保留舊 IDs、只對新 rows 按組別順序配置可用 ID 的案例。執行 `python -m unittest tests.test_dxf_review_confirmation tests.test_dxf_review_workflow tests.test_dxf_review_recovery tests.test_dxf_source_exclusion tests.test_project_persistence -v`，確認未改 Project／Review 版本、row schema 或新增 migration。（分組 spec「圍令編號」「正式契約」；Design D2～D3）
- [x] 3.5 為既有 state 結構的合法 token 擴充加入七項 regression：legacy 僅 `waler` 仍為第一層；新 `waler_secondary` serialize／deserialize 原值保留；Pause→disk Resume 保留；same-fingerprint cache Resume 保留且比較完整用途；同 version 的 unknown／illegal token 依原分類驗證拒絕；Save／rebuild／可驗證 recovery 不降回第一層、ignore、unknown 或刪除；Project／Review state version 完全不變。另驗證沒有 DXF state 不補造 grouping、不新增 backward-reader 保證或 downgrade migration。（分組 spec「既有 Review state 結構」；Design D3 value-space compatibility；未來 workflow／recovery／persistence 測試）

## 4. Review 清單分組檢視

- [x] 4.1 在 `dialog.py` 加入全部圍令／第一層／第二層 filter 與列／選取明細標籤，與現有狀態／等級篩選組合；測試 formal、provisional／blocking model、無 model unresolved 及跨組問題在正確檢視出現，canonical ProblemRecord 不重複；完全重疊時明示分組保留與既有工程阻擋兩件事，不改原 diagnostics 或保證填高程即可合法。（分組 spec「Review 清單」「不同組來源」；未來 `test_dxf_review_items`、`test_dxf_review_layout`）
- [x] 4.2 補上清單篩選不改 Preview 開關、selection identity、問題總數、blocking、完成資格、排除與確認的回歸；執行 `python -m unittest tests.test_dxf_review_items tests.test_dxf_review_layout tests.test_dxf_review_settings -v`。（分組 spec「Review 清單」；Design D4）

## 5. Preview 九項顯示與互動

- [x] 5.1 以明確 display-item 表取代八角色／前六項切片假設，建立兩組圍令獨立開關；更新本機 preference sanitize，測試舊 `waler=False` 只關第一層、新第二層預設顯示、兩組各自還原及舊 auxiliary fallback。（顯示 delta「各構件角色」「顯示偏好」；Design D4）
- [x] 5.2 將正式 member、來源外框／文字、HATCH evidence、diagnostic／unresolved drawing、fit bounds 與 hit index 接上同一組別 predicate；測試只隱藏一組、未聚焦隱藏內容不可命中、stale index 失效，以及 focus／candidate／工具例外維持既有資格。（顯示 delta「一致的角色篩選」「隱藏內容不得保留圖面命中」及未修改主規格）
- [x] 5.3 更新單行摘要與批次操作為九項、原始外框另計；測試 9/9、7/9、8/9、0/9、第二層空集合仍計入、單次／batch 一次 projection、batch no-op 不 render，以及收合／Resume 不改顯示值。（顯示 delta「單行摘要」「摘要」「批次」；`test_dxf_preview_visibility`）
- [x] 5.4 調整展開布局使兩組完整文字與九項可在 640×480 使用，保留 1100×800 預設、viewport、Tab／Escape 及 focus 行為；執行 `python -m unittest tests.test_dxf_preview_visibility tests.test_dxf_review_layout tests.test_dxf_review_workflow -v`，並以真實 Tk 在兩個尺寸操作／截圖檢查，記錄結果，不以提高最小尺寸解決。（顯示 delta「視窗工作區契約」；Design D4／D5）

## 6. 綜合驗證與文件

- [x] 6.1 使用 Y1A、Y29_test、y29第一層及 Y05 fixtures 驗證全第一層預設與既有幾何／材料／ID／rows 等價；加入合法兩組及跨組重疊 blocking 的端到端案例，覆蓋分類→Review→Pause／Resume→合法 Project 匯入／保存，並記錄 fixtures 是否可用。（分組 spec 全部 scenarios；Design D5）
- [x] 6.2 執行 `python -m unittest tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -v`，確認新 pure 分組 helper 不引入 GUI、Infrastructure 或 Solver 依賴。（Design「Architecture Alignment」）
- [x] 6.3 完成 focused checks 後執行最終 DXF regression：`python -m unittest discover -s tests -p "test_dxf*.py" -v`；再執行 `python -m unittest tests.test_double_support tests.test_solver_input_builder tests.test_project_persistence -v`，確認兩組接續既有下游 contract。記錄 skips／已知既有失敗，不刪除測試、降低 assertion 或修改 Solver 規則。（Proposal「不變事項」；分組 spec「正式契約」）
- [x] 6.4 實作與驗證成立後，更新 `docs/WORKFLOW.md` 的分組操作／保存流程及 `docs/ARCHITECTURE.md` 的用途與工程角色邊界；對照實作與本 proposal，確認不宣稱已支援高程、連接隔離或主畫面分組，也不修改無關 Domain／Solver truth。（Proposal「Impact」）
- [x] 6.5 執行 `openspec validate add-dxf-waler-level-groups --strict` 及 OpenSpec implementation verification，逐項對照兩份 specs、Design D1～D5 與上述 tasks；確認所有完成項目有證據、沒有超出 proposal scope，將已知限制與未完成事項列入交付報告，不自行 archive。（全部驗收條件）

所有 Python 測試命令使用專案 `.venv\Scripts\python.exe` 執行。以上 fixtures／tests／implementation verification／長期文件更新由本次授權的 apply 執行。先前規劃修正階段在 strict 通過後曾逐項唯讀檢查 Proposal／Design／兩份 deltas／Tasks 的七項一致性：跨組 blocker、實際 W* lifecycle、token round-trip／不升版理由、全部 destructive group boundaries、非高程／材料／連接豁免、all-first 基線，以及顯示／篩選不改 canonical truth。無衝突後才將 proposal 的 Planning status 設為 READY FOR APPLY；它只代表文件就緒。


## Apply 驗證紀錄（2026-10-17）

### 授權與依賴基線

使用者在 `revise-support-zoning-common-regions` 完成 apply 後，明確授權最後檢查通過即 apply 本 change。已重讀 context、確認 spec-driven ready／0 of 23，並於修改前通過 strict。共同區域完成基線保留：DXF 新 Strut rows 的 Zoning 留白，不恢復已退出的 initial Zoning production 入口。Planning 階段的「只改文件」限制是前一輪的歷史紀錄，本輪依明確授權執行實作、測試及 task 6.4 的兩份長期文件更新。

### 規格／實作／測試對照

| 驗收範圍 | 實作及 evidence |
| --- | --- |
| 來源用途、兩組聯集及既有預設 | `layer_roles.py` 的 pure usage／engineering role／group／display key 投影；importer 入口先驗證 token 再投影，第二層獨立滿足必要性；四份 presets 改第一層標籤。`test_dxf_waler_level_groups` 與 `test_dxf_input` 覆蓋合法、非法、缺組、legacy 與未知檔案。 |
| 所有 destructive consolidation 的 group boundary | 原 HATCH equivalent-boundary suppression、connected LINE merge、outline／rail／centerline 收斂及 envelope／topology 均保留 layer/root scope；每個 layer 只有一個用途，因此不跨組；唯一跨 layer 的 candidate dedup 改為各組分別執行。新 synthetic 測試驗證跨組 LINE 保留、第二層 HATCH RC／800 mm、組內 evidence suppression、failed evidence 不生成第二個待修來源及同組 dedup。 |
| 合併後既有工程檢核 | canonical engineering role 仍為 Waler；contact／terminal／Strut／Brace 沿用聯集。完全重疊 fixture 保留兩個獨立來源，原 `WALER_OVERLAP_COMPETITION` error、ambiguous connection 等 blocker 保留，不能輸出 rows；UI 明示分組保留與欠缺高程隔離，不改 canonical diagnostics。 |
| W* ID lifecycle | 在原 `_make_waler()` enumeration 前保留組內排序並先第一層。新測試驗 formal model＋source-only unresolved、第一層 provisional model、第一層無 model、second-only、layer 交錯、第一層新增後 source-keyed 材料 replay／signature 失效／連接重建及 Append 跳過既有 W1／W3。無 model 不占號，仍存在的 blocking model 占號。 |
| Review state 合法值、cache／disk／recovery | classification／assignments 保留 `waler_secondary`；版本維持 Project 4／Review 2。cache 比較完整用途（缺省 ignore 正規化）、來源 fingerprint 及合法值，不能以工程角色等價代替；assignment-only 保存形狀也保留第二層。新版 Save／Pause／disk rebuild／cache Resume／隔離 changed-fingerprint recovery／Project 重開均有新測試。未知 token 拒絕，failed classification edit 不覆寫 committed state，Save 也不能越過重新辨識。 |
| 確認與人工決策 | 第一層 signature 原 payload 不變；第二層增加 group discriminator，既有 Waler ID 仍在 signature 中。改組、增減及重編透過既有 canonical source identity 重播並重驗，確認不能直接搬移。材料覆寫、排除／復原、來源恢復及當次 connection map 皆有 regression。 |
| Review 清單 | 全部構件／全部圍令／第一層／第二層 filter 只改 Tree projection；formal、provisional、source-only 待修及跨組 problems 的來源可定位。跨組問題以來源集合顯示多組，不複製 ProblemRecord。新增測試確認 hidden selection key、canonical items／messages、blocking truth 不變，以及明細補充工程限制。 |
| Preview 九個顯示項目 | 明確 display table 取代切片，兩組各自控制 member、來源、文字、HATCH／diagnostic、fit 與命中；來源 tag／geometry signature 也含有效 display key。既有 render eligibility、focus／工具例外、原始外框、batch once／no-op、viewport 與 lifecycle 不變。`test_dxf_preview_visibility` 覆蓋兩組獨立 source tags／member hits／error index／focus、6/9、7/9、8/9、9/9、0/9 及舊偏好 fallback。 |
| Project／Solver／沒有 DXF state | 沿用既有 rows 與 opaque DXF state，沒有新增 Project／Domain／Solver 欄位或版本。新測試保存合法兩組再重開、Append ID map 與 manual Project 的 state 仍為 None；下游與 boundary suites 見下列結果。 |

### 已完成檢查與已知限制

- 新 `test_dxf_waler_level_groups`：19 tests 通過；包括合法兩組與完全重疊 blocking 的合成 DXF，不修改 runtime fixtures／assets。
- 分組／Preview／settings／layout focused run：131 tests 通過；後續補入 Tree filter 與 overlap 明細說明兩項新 regression 後，分組模組 19 tests 再次通過。統計為各次 suite 結果，不相加冒充獨立 tests 數。
- state reader／constructor 最後補強後，分組＋recovery＋Workflow 主測試類：92 tests 通過；assignment-only、foreign-fingerprint cache、完整用途 cache、legacy fallback、failed classification 及 Save guard 都有覆蓋。
- 架構 boundaries：`test_dxf_module_boundaries`／`test_application_domain_boundaries`／`test_presentation_module_boundaries`，26 tests 通過。沒有新增 GUI／Infrastructure／Solver 反向依賴。
- 下游 `test_double_support`／`test_solver_input_builder`／`test_project_persistence`：110 tests 通過。
- 全 DXF discovery 首輪：1047 tests，6 errors、1 skip。六項均是 BIM／CornerBrace／topology regression 的三份測試 helper 尚保留舊中文用途 key，改為第一層／第二層合法標籤後保留全部工程 assertions；受影響三模組完整重跑 217 tests 全部通過，六項錯誤已解決，包含原先 setUpClass 失敗而未執行的案例；其餘首輪沒有失敗。未將重跑次數加到獨立 tests 總數，也沒有再執行整套 DXF discovery。Skip 為缺少 repository 根目錄 `source_配置標註.dxf` 的既有 SaveAs 比對 fixture，不創造素材或略過 assertion。
- 四份實際素材均存在。以撤回本次 importer 差異的記憶體 baseline 模組比對，重建原碼的 CRLF SHA-256 與修改前 snapshot 相符；新版／baseline 完整 `to_debug_dict()` 精確相等。Y29_test 為 20 Waler／40 Strut、y29第一層 10／38、Y1A 4／15、Y05 16／21；只有原本可匯入的 Y1A 另比對 rows 精確相等。其餘案例原有 blocking 不藉本 change 解除。
- 真實 Tk smoke 已在沙箱外完成（沙箱內 Tcl 初始化失敗，未改系統 Tcl／Python）：1100×800 canvas 收合／展開 642／469 px，640×480 為 322／149 px；十個 value controls 及 batch 均在視窗內，可操作兩組獨立開關，摘要及收合／展開焦點正確。以正式首次開窗→辨識→明確 fit 流程驗證 W1／W2／S1 畫面及命中，使用指定 HWND 截圖避免桌面遮蔽；已視覺核對兩個尺寸。截圖暫存在本機 Temp 的 `waler-preview-1100.png`／`waler-preview-640.png`，不寫入 assets 或 UI 偏好。
- 此功能不提供數值高程或同高程連接隔離；完全平面重疊仍可能 blocking。既有 raw-order 同鍵排序限制保留，不新增永久 W* identity 或幾何 tie-break。
- 本次只修改六個 DXF production modules（含新增 pure helper）、對應 tests、本 change 的 design／tasks，以及 task 6.4 指定的 Architecture／Workflow。沒有修改 Main、Application、Domain、Algorithms、Project row schema／版本、Review state version、主規格或素材，沒有執行 sync、archive 或 Git state-changing operations。期間其他流程封存共同區域 change 並更新其歷程，該外部變更保留且不算成本次修改。

### 最終狀態

**APPLY COMPLETE — 23／23 tasks 完成。**

最後 `openspec validate add-dxf-waler-level-groups --strict` 通過；scoped `git diff --check`、五份 planning artifacts 的導航／編碼／本地連結檢查通過。

依 `openspec-verify-change` 完成實作驗證：Completeness 對照 23 tasks 與兩份 delta 的 17 Requirements（分組 9、顯示 8）；Correctness 對照 43＋48 個 scenarios 的程式路徑、上述 regression／synthetic／素材基線及真實 Tk evidence；Coherence 對照 D1～D5 與 Architecture Alignment，沒有發現未實作需求、設計矛盾或擴大工程豁免。沒有未解 CRITICAL；唯一未執行測試是上述既有缺 fixture 的 SaveAs 比對，不宣稱該案例通過。

完整 DXF discovery 的首輪失敗、三模組修正與 217 tests 重驗均如實保留；最後額外的 19-test 分組 run 通過，包含完整 Review 確認→合法兩組 rows→Project 保存→重開，以及最後缺組提示文字。沒有將多次重跑的 tests 數相加，沒有宣稱修正後重跑了整套 discovery。

相對執行前 snapshot，本次擁有的修改共 18 個檔案：六個 DXF production modules、八份 tests、本 change design／tasks、兩份規劃指定長期文件。再次確認 Project／Review 版本、Application／Domain／Algorithms、主規格及 assets 未變；共同區域 change 的外部封存及 history 更新保留。本次未執行 sync、archive 或 Git state-changing operations。


## Sync／Archive 紀錄（2026-10-17）

使用者明確選擇「同步主規格後封存」。已同步 `dxf-waler-level-groups`（新增 9 requirements／43 scenarios）與 `dxf-review-layer-visibility`（8 modified requirements，其中 1 項標題 rename；48 delta scenarios），保留未修改的 4 visibility requirements／13 scenarios。兩份主規格共 21 requirements／104 scenarios；17 個 delta requirements／91 scenarios 全文逐項匹配，舊摘要 requirement 名稱已移除，沒有剩餘 sync operations。新 capability Purpose 沿用 delta，兩份主規格皆保留閱讀導航，無 delta operation headers。

`openspec validate --specs --strict`：46 passed／0 failed；change strict 及 scoped diff checks 通過。確認 artifacts 全部 done、tasks 23／23，依先前 implementation verification 紀錄封存；本輪沒有重新執行 production tests，也沒有新增測試通過的宣稱。

已移動至 `openspec/changes/archive/2026-10-17-add-dxf-waler-level-groups/`，保留 `.openspec.yaml` 與全部 artifacts；已使用 `tools.development_history` 更新 `docs/DEVELOPMENT_HISTORY.md`，結果為 `updated`，沒有 pending marker。本次 archive 不修改 production code、tests、schema／state version、assets、其他 active changes 或既有 archive。
