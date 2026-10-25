# 構件中心高程設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | `proposal.md`「範圍與已確認決策」「相容性與能力邊界」；D1～D3 | 理解數值、覆蓋操作及資料唯一來源 |
| P0 現在必讀 | D4、D5 | 先看身分重建、無 key／碰撞及確認政策；詳細 code path 需要時再查 |
| P1 實作前閱讀 | D6、Architecture Alignment；兩份新增 capability spec；`tasks.md` | 實作入口、整合與驗證 |
| P2 需要時再讀 | 兩份既有 capability delta；風險與部署 | 修改 recovery、serializer 時閱讀；Solver／匯出可先跳過 |

## 方案摘要

Review Workflow 保存「各組上次套用值」與「各構件實際高程」，Dialog 只持有勾選及輸入草稿。勾選套用是一次完整覆蓋，不存在持續繼承；個別修改只更新該構件。完成匯入時，三類正式構件高程經同一份 ID mapping 轉入 Project aggregate，角撐／托梁留在 DXF state。Project 以選用頂層 `member_elevations` 保存可持久化的三類正式資料，維持既有 rows 與 schema 版本；無 key 暫存值與碰撞值依 D4 不保存。

## 決策對照

| Decision | 選擇及原因 | 拒絕的替代方案 | 對應 spec／task |
| --- | --- | --- | --- |
| D1 | m 輸入、整數 mm canonical 值，明確未設定 | float 比較或 DXF Z 推定 | center「中心高程數值」；tasks 1 |
| D2 | 每次全不勾、只覆蓋選中組，原子套用 | 首次自勾、全案共用、保留個別例外 | center「四組」「勾選覆蓋」；tasks 2 |
| D3 | Workflow／ProjectDataModel 分階段擁有正式值 | Tk 變數持久化、從顯示代號推斷 | persistence「唯一來源」；tasks 1、3 |
| D4 | 沿用既有 replay key；無 key 僅 session 有效、碰撞不採用；高程不進確認簽章 | 新增人工身分／切段 discriminator、collection index、顯示 ID 猜配、高程改值即清確認 | persistence「重建」「無 replay key」「身分碰撞」「高程變更不影響確認」及 relink delta；tasks 2～3 |
| D5 | 選用頂層 extension，舊檔缺少即未設定 | 必要 row 欄位再由 loader 補值／migration | compatibility delta、persistence「Project」；tasks 4 |
| D6 | Review 個別欄位與 Main 三類工程資訊；本次不消費高程求解 | Main 批次或角撐／托梁新頁面、順便改連接 | center「個別修改」「工程邊界」；tasks 5～6 |

## 現況與限制（Context）

動機見 proposal 的 Why。已讀現有 `dialog.py` 的 `_build_high_impact_settings()`、圖層設定草稿／套用及 `_engineering_data_rows()`；Review Workflow 的 staged recognition、snapshot、revision 與 `serialize_review_state()`；`ProjectService.stage_dxf_review_apply()`／hydrate／build payload；`ProjectDataModel.to_case_data()`；Main 的三類 detail commit；persistence 的 input row 完全比對。

現況沒有構件高程。`to_project_rows()` 會重新配置正式 ID，並另外回傳 auxiliary rows；ProjectService 僅採用三類正式 rows。Review 重啟會重新辨識再 replay，不能只在 converted debug snapshot 加值就假定已能延續。Project row 增欄位會使舊檔被現行 exact-shape validator 拒絕；本設計不走此路。

規劃階段已對照 `test_dxf_review_settings.py`、`test_dxf_review_workflow.py`、`test_main_project_editing.py`、`test_project_service.py`、`test_project_persistence.py` 及 architecture boundary tests。以下白箱紀錄反映 apply 前的現況；本次高程實作與測試進度由 `tasks.md` 追蹤。

前置分組已完成 apply 並封存，現行契約見 `../../specs/dxf-waler-level-groups/spec.md`；歷程位於 `../archive/2026-10-17-add-dxf-waler-level-groups/`。已核對實作的 `layer_roles.waler_groups()`、Workflow 完整用途 cache 檢查、Waler confirmation 的第二層 discriminator，以及先第一層再第二層的 W* 配置。前次唯讀檢查執行 `python -B -m unittest tests.test_dxf_waler_level_groups -q`，19 tests 通過；這是既有分組 regression 的結果，不代表尚未實作的高程 tests 已通過。

## 設計目標與非目標（Goals / Non-Goals）

目標是在現有流程加入可驗證的工程數值和完整 transaction，而不讓平面座標或 Solver DTO 隱性改成三維。UI／流程範圍見 proposal。以下 identity、JSON extension、數值 parser 及 recovery 保守策略是本提案的實作選擇，不是使用者額外確認的連接工程規則。

## 決策（Decisions）

### D1：中心高程採精確整數毫米

新增小型 Domain value／純驗證，例如 `domain/member_elevation.py`：canonical `int | None`，整數表示 mm；`None` 表示未設定。UI／邊界用十進位字串解析 m，再精確乘 1000；拒絕 bool、非有限值及無法精確表示成整數 mm 的值，不暗中四捨五入。`-3.500` 對應 `-3500`；正值、0、負值都可設定；`-0.000` 正規化為 0。顯示固定三位小數，不以 float 精度決定是否變更。

數值超過三位但只有尾零時可精確解析，例如 `1.0000` 與 `1.000` 等價；`1.0001` 回報精度錯誤。此為細部輸入政策，不增加工程高程上下限。所有入口使用相同 parser／formatter。未設定顯示「未設定」，編輯器留白。Review／Main 個別欄位空白提交為 no-op：保留原值（含未設定）、dirty、確認及 results，不新增 dirty；批次勾選列空白仍為整批驗證失敗。本次沒有將高程清回未設定的命令。

「絕對數值」表示相對使用者採用的專案工程基準直接輸入中心高程；不承諾海拔座標系、datum conversion、跟隨 XY local origin，也不自動讀取 HATCH／INSERT 的 DXF elevation。

### D2：四組是覆蓋命令，不是繼承關係

設定列新增「高程」按鈕，使用一個四列小視窗：

| 穩定鍵 | 標籤 | 來源 |
| --- | --- | --- |
| `primary_support` | 第一層圍令／支撐／角撐 | 第一層 Waler + Strut + CornerBrace |
| `secondary_waler` | 第二層圍令 | 第二層 Waler |
| `brace` | 斜撐 | Brace |
| `beam` | 托梁 | Beam |

每列有勾選與中心高程輸入，底部「套用／取消」。每次開啟勾選全部 False，輸入顯示各組上次成功套用值（首次無值留白），沒有全案共用欄位、首次向導或自動選中差異組。無目前可設定構件的組停用；provisional 但已有可靠 source identity 的 model 可設定，未形成構件的待修來源不造假 model。

Waler 的批次歸組只查目前 member 的來源圖層及正式 `layer_classification`，沿用 D4 的 pure 查詢；不能使用 Dialog `_review_item_groups()`，因該函式為顯示跨組診斷，會把問題引用的另一組來源也納入。診斷可同時出現在兩組，不代表單一構件可以被兩列重複套用。

一次套用先完成所有勾選列的 validation、目前 revision／subject 檢查，再產生 staged assignments 及 group history，一次提交。Waler 無法唯一歸組時，不得默默漏掉該構件或略過其中一列；整批拒絕並指出構件及分類問題，即使其他勾選列有效也不提交。該 Waler 個別欄位亦須先修正分類才可設定。未勾選列不驗證其輸入草稿，也不保存該草稿。沒有勾選為無變更操作；勾選但未填或任一列無效則整批不提交。

即使 group history 與輸入相同，也不能提前跳過：某構件可能已有個別例外，仍須重新覆蓋。只有所有目標實際值、history 及 review 狀態均未變時才是真 no-op；明確設定解除 requires_review 也是狀態變更，空白個別提交則不解除。未改狀態不 dirty、不失效確認。已變更則回報實際 changed subjects。使用者以勾選明確選擇覆蓋，不另外加入第二次覆蓋確認。

### D3：資料所有權與實際值

Live Review 的唯一 authority 是 `DXFReviewWorkflow`，新增 pure `dxf_import/member_elevations.py` 管理分組、source-keyed assignments、驗證與 replay。Workflow snapshot 提供查詢投影；Tk variables 不保存正式值。需要結果 consumer 時，將高程投影到 immutable member view；consumer 不把 member projection 當另一份可回寫 truth。

`group_values_mm` 只記錄上次明確批次輸入；每個構件的實際值才是查詢結果。個別修改不反寫 group history，也不修改同組其他構件，沒有沿用旗標、重設為跟隨或數值相等即跟隨的推定。

暫停後 Main 接手序列化 Review state；完成匯入後，三類正式高程以 ProjectDataModel 的 `member_elevations` metadata 為唯一來源，角撐／托梁實際高程留在 completed DXF state。本次不增加它們的 Main 編輯 owner。完成後修改正式構件不得再從 completed DXF snapshot 把舊值覆寫回來；該 snapshot 對三類正式構件只屬匯入歷史。

### D4：來源身分、重新辨識與來源恢復

#### W1：人工決策的現有 key 與 replay（唯讀白箱）

下表記錄現況，不宣稱現有程式已保存高程。路徑以 repository root 為基準，行號為本次檢查定位。

| 現有路徑 | 已證明的身分與重建方式 | 高程實作約束 |
| --- | --- | --- |
| `dxf_import/source_exclusion.py:63`、`:516`、`:839`、`:852` | `canonical_source_identity` 為 role＋正規化 handles；`capture_member_manual_override` 保存人工 WCS 起終點、geometry selection source、正式化旗標、接觸面調整等。`_unique_member_for_override` 只接受同 role／handles 恰好一個 member；display ID 不是 replay key | 唯一來源人工決策以 fingerprint＋role／handles 綁定；端點值、接觸面值是決策內容，不作新的身分。一般 override 沒有多實體 slot，不能聲稱同 handles 的多構件都可 replay |
| `dxf_import/waler_engineering_line_repair.py:654`；`source_exclusion.py:852` | `formalize_waler_engineering_line`；replay 明確使用 `allow_automatic_replacement=True`，同來源已有自動正式圍令時仍重套人工正式線。缺 member 或多筆同來源不保證重建成功 | 先 replay 人工正式化，再綁回該決策的高程；不得因自動辨識軸線／正式狀態改變而清空已有效重建的人工決策高程 |
| `dxf_import/candidate_points.py:1794`、`:2017`、`:2136`、`:2178`；`source_exclusion.py:933`、`:1041` | 人工起終點／CAD 線依保存的 WCS 值重建候選點並套用，不延用暫時 point ID；接觸面在幾何 replay 與 baseline 初始化後套用 | 候選點 ID／座標草稿不是高程 key；同一來源決策改端點或接觸面不自行換高程 identity |
| `dxf_import/models.py:705`、`:738`；`corner_brace_repair.py:340`、`:364`、`:1815`；`source_exclusion.py:1124` | `CornerBraceRepairSubjectKey` 含 fingerprint、handles、target_kind、原始 `base_geometry_key`；provenance 保存原 subject_key、採用端點、依賴來源及 preferred ID。未辨識角撐可人工建立；replay 唯一匹配原 subject_key 後重建，不以採用後幾何或暫時 candidate ID 配對 | 人工角撐高程直接綁保存的原 provenance.subject_key。原 subject 改變／消失不搬舊高程；有新構件時未設定、requires_review，完成 gate 阻擋。完全無目前構件可對應時，舊記錄 disabled、保留原因，不單獨阻擋完成 |

Review extension `center_elevations` 採 `format_version: 1`、四組 `group_values_mm`（可為 null）及 assignment records。assignment 保存 fingerprint scope 下的工程 role、正規化 handles、下表中既有的 discriminator／人工 replay key、當時 Waler 組別及 canonical 高程。兩個圍令用途仍為 `waler` role，不新增 `waler_secondary` 工程角色。人工高程綁定既有 replay 所用的 key：一般決策為 source_exclusion 的 role＋handles 唯一匹配，人工角撐為保存的 repair_subject_key；不新增 UUID、幾何雜湊或另一套人工身分機制。先依原 manual replay 重建，再解析高程，不能用 replay 前的自動幾何取代人工 key。

#### Review 清單沒有 replay key 的邊界檢查

**結論：一般 DXF 匯入／人工修補建立路徑未找到無 key 的構件，但 Review 投影邊界確實容許此類輸入。** `dxf_import/validation.py:1216 build_review_items` 在 `:1241`～`:1257` 對每個 member 建立 recognized row，不檢查 handles 非空；`models.py:293 Waler`、`:382 Strut`、`:491 Brace`、`:552 AuxiliaryComponent`（Beam／CornerBrace 繼承）也不拒絕空 handles。`review_workflow.py:234` 的 `initial_world_result` 可接收這類結果。以 `python -B` 在記憶體構造五類角色、`source_handles=()`，呼叫 `build_review_items(result, ())`，五者均出現在清單；沒有檔案或 tests 修改。

無 key 的範圍為 **Waler、Strut、Brace、Beam、CornerBrace 中缺少來源 handles，且無可用保存 repair_subject_key 的實體**；不是這五種角色一律無 key。`source_exclusion.py:516` 在 handles 為空時不擷取 override；`corner_brace_repair.py:364` 在缺 handles 時拒絕 repair key。一般 importer 的 `:1608`／`:1625`／`:1647`／`:1660` 由候選來源帶入 handles；`:1211` 的既有 `NO_HANDLE_*` fallback 仍是 importer 提供的來源 key，不等同空 key。人工角撐 `corner_brace_repair.py:913` 使用原來源 handles，正式採用另保存 provenance。`validation.py:1285` 的 unresolved 與 `:1311` 的 excluded rows 不是可設定的 live member，不能為它們造出高程構件。

對真正無 replay key 的 live member，允許在既有選定 subject／revision 範圍設定當次 session 高程；不新增持久身分，不序列化該暫存值到 assignments、dormant、auxiliary 歷史、debug snapshot 或其他 Project 高程保存出口，也不能藉完成匯入將暫存值變成可持久化來源值。UI 在輸入及續作缺值時明示「此構件沒有可重建的來源身分，高程僅本次有效；續作後須重新設定」。磁碟續作或重新辨識重建後，不延用清單 key／顯示 ID／row index，該構件高程為未設定、requires_review。使用者在目前 session 明確設定後可通過高程 gate；原有其他 gates 照常。純座標投影未重建 member 時不視為新 session。Main 三類正式 member 若日後依正式 ID 重新明確輸入，是新的一次正式編輯，不是搬移無 key 的舊暫存值。

#### W2：一個 DXF 來源對應多 member 的現有路徑

| 路徑／結果 | 現有 discriminator 與限制 | 高程 identity |
| --- | --- | --- |
| `recognition.py:210 _route_bim_joist_block` → `joist_recognition.py:325 _source_axes` → `importer.py:1660 _make_auxiliary` | paired Beam 共用 root；既有 `joist_assembly_key`＋`joist_axis_slot`（0／1），source key 亦含 axis slot。Column terminal recovery 保留原 slot，未新增切段 member | role／handles＋assembly key＋axis slot，不用 BM* 或集合順序 |
| `recognition.py:889 _corner_brace_candidates_from_group` | 一組來源可有多個 body hypothesis；source key 含 `body.signature`，evidence 保存 body signature。人工修補已有上述原始 subject_key | 自動實體沿用既有 body evidence discriminator；人工實體直接用 replay 的 provenance.subject_key。key 改變視為新構件，key 碰撞套用下述通用保護，不新增幾何猜配 |
| `support_pairing.py:37`、`:50`、`:299 detect_double_support_candidates`；`models.py:1287 to_project_rows` | 雙路支撐是配對既有 Struts；pair identity 是兩個正規化來源 identity，沒有再產生兩支 Strut。G* 是共同配置結果，不是每路 key | 每支 Strut 自身 role／handles；不以 pair 順序或 G* 綁高程。同 root 生兩支 Strut 的 lane slot 未存在，不能冒用此路徑支持 |
| `candidate_points.py:1113 associate_components_to_struts`、`:1580`、`:1613`；`recognition.py _finalize_contextual_strut_waler_spans` | 中間柱／托梁只更新 Strut 的 positions／關聯，contextual spans 調整既有端點。本次沿所有 model 建立點檢查，未找到將 Strut／Waler 切成多 member 的實作 | 本 change 不設計切段專用 discriminator；若解析出相同 identity，採通用碰撞保護，不發明 segment_index、station、端點 hash 或排序 heuristic |
| `importer.py:1475 _validate_one_model_per_source`；`:788`～`:839` 的 model materialization | 同 role／handle 多 model 通常報 critical `MULTIPLE_MODELS_FROM_ONE_SOURCE`；僅特定 CornerBrace 方法與同 assembly、slots {0,1} 的雙 Beam 有例外 | 通用高程 identity 碰撞保護獨立檢查所有 live 適用構件；相關高程皆不採用、不保存，requires_review 並阻擋完成，不取第一筆 |

以上 `recognition.py` 等未附目錄者均位於 `dxf_import/`。雙路支撐不是新增模型路徑；切段也不是目前可證明存在的路徑。本次以通用碰撞規則處理，不等待或新增切段辨識／連接演算法。

**通用身分碰撞保護**：在採用／恢復 assignments 與建立序列化投影前，檢查全部目前未排除適用構件的高程 identity；兩個以上解析出相同有效 identity 時，相關構件的所有高程（不論來自批次、個別或舊 assignment）皆不採用，也不得保存到 assignments、dormant、completed auxiliary 或正式 Project 映射。全部標 requires_review 並阻止完成，UI 指出全部相關構件、衝突 identity 及「請檢查來源」。空 key 不合併成同一有效 identity，改走無 key 的 session 規則。不得 first match、任意分配、臨時加 ordinal 或利用個別設定繞過；須先修正來源使 identity 唯一，再明確設定。保存 paused Review 可保留缺值與問題，不得藉此保存碰撞值。此規則是 Review 身分驗證，與 D5「正式 Project 非法引用拒絕存檔、不自動刪除」各管其邊界。

同一已辨識角撐首次採用人工修補時，身分由自動來源 discriminator 轉為 provenance 的原 repair_subject_key。只由 `commit_corner_brace_repair()` 已重驗的 before／after subject 明確搬移目前有效值，且兩端來源、組別相同並唯一、新 key 無既有記錄或碰撞才可搬移；此為同一修補命令的採用交易，不是 replay 猜配。一般重建與 subject 改變不執行這項搬移，仍依 exact key 恢復或要求重設。

Waler 分組直接呼叫已交付的 `dxf_import.layer_roles.waler_groups(classification, source_layers, legacy_waler=...)`，不解析中文 label、Remark、W* ID 或材料。構件使用自身 `source_layer` 查詢；只有已證明為 Waler 且整份分類缺少的 legacy 情形，才允許原有第一層 fallback。明確 ignore、其他用途或有 map 卻缺少來源分類時，不得因查不到而預設第一層；非法用途沿用既有 validator 拒絕。回傳組別必須唯一才能參與高程批次；空集合或多組不能任選或跨組重複套用，應回報需檢查分類。

- 同 fingerprint、同 role／實體 identity／Waler 組別：重新辨識、局部座標切換、改端點、同來源修補、暫停／續作皆恢復實際值，包括個別例外。人工正式化／修補先依 W1 replay 成功，再恢復其高程，不因自動辨識線變動而清空。
- 排除時保留 dormant assignment；排除構件不參與批次／完成缺值檢查。還原時比較該 dormant 值與目前所屬組最新成功批次歷史；有歷史且不相等時保留原 record、標 `requires_review`，不得視為有效實際高程或直接完成。使用者須明確個別設定（可再次確認原數值）或勾選覆蓋解決；不得自動採用任一值。無組歷史或值相同且其他身分條件有效時可恢復。
- 人工 subject 改變／消失：採已確認的 A 政策。有重新出現或替代的新構件時，視為新 subject，高程未設定、requires_review，明確設定前阻止完成。完全沒有目前構件可對應時，舊 record 列 disabled、保留原記錄及「來源已不存在／無目前構件可對應」原因；不造幽靈 member、不移轉舊值，也不單獨阻擋完成或要求額外確認。完成 gate 只計目前未排除適用構件；其他既有工程阻擋照常。identity 碰撞仍優先適用「不採用、不保存」，不得以 disabled 歷史保留碰撞值。
- 新構件、移組、來源合併／拆分或不能唯一重綁：不套用歷史 group value；實際值為未設定並提示需重設。history 是輸入歷史，不是自動作用的 policy。
- Changed-fingerprint recovery：保守不移轉舊實際高程。可定位的候選 subject／group history 顯示 requires_review，已失去 subject 的 assignment disabled；group history 僅可供使用者檢視並重新勾選套用，不替新候選補值。這是防止無法證明高程仍有效的設計選擇，不改既有 critical-member matching 算法。

Exact-source Relink 只更新來源參照，保留 extension；失敗、stale 或取消均不部分採用。同 fingerprint cache 必須沿用現有完整 source usage classification 比較，不得把兩組先轉成相同工程 role 再判定相容；cache 有高程投影時，也須與目前高程 assignments 一致，否則重建投影，不可沿用舊值。

#### W4：確認簽章現況與高程不納入的決策

`dxf_import/review_confirmation.py:65` 的 confirmation identity 是 role／handles，`:175 review_confirmation_signature` 將 members、coordinate system、Waler contact review、problems 及第二層 `waler_groups` discriminator 轉成 canonical JSON 後 SHA-256。一般 member payload 用 `asdict`（包含 ID 等 facts）；CornerBrace 在 `:113` 轉成來源身分並去除顯示／暫時依據。paired Beam 的同 root／assembly 兩個 members 共同進入同份 signature，並收集該來源 Beam 問題。

`:293 valid_review_confirmations` 重算並過濾失配／已排除／不合資格的確認；`review_workflow.py:458 _rebuild_derived_state`、`:544 _mutation_result` 及 `:1938 serialize_review_state` 會重驗。

**決策：高程不納入 confirmation signature。** 批次／個別高程、組歷史及高程專用 review 狀態變更都不改原確認 payload，不使既有確認失效，paired Beam 的共享 assembly 也相同。理由是本 change 高程無工程用途，缺值／requires_review 由獨立完成 gate 管理；後續高程連接 change 再決定是否納入。拒絕「有值才加入 canonical 高程」方案，避免沒有工程用途的輸入反覆要求使用者確認。

高程 metadata 留在原簽章 payload 外；若為 view 投影新增 member 欄位，必須在 `asdict` 邊界明確排除。新增高程驗證提示亦不得混入原 confirmation 的 problems payload；使用獨立高程完成檢查／UI 提示。第一層 legacy signature 與第二層 `waler_groups` discriminator 在未設定及已設定高程時皆保持不變。原幾何、材料、ID、分類等 facts 改變仍按既有完整 signature 重驗，不能新增 ID-insensitive 捷徑；原 geometry／connection diagnostics 保持原狀。

### D5：Project 選用 extension 與生命週期

Project 頂層新增選用 `member_elevations`：

```json
{
  "format_version": 1,
  "walers": {"W1": -3500},
  "struts": {"S1": -3500},
  "braces": {"B1": -3500}
}
```

已設定的正式 member 才有 map entry，缺少 entry 表示未設定。區塊缺少是合法舊狀態；存在時必須是完整上述結構、版本 1、三個 maps，值為排除 bool 的整數 mm，reference 必須指向對應現有 table ID，不接受 null 區塊、未知 role／ID／欄位、字串／float 值。錯誤在 hydration 前拒絕整筆 payload並保留目前 state。不把選用理解為忽略損壞區塊。

既有 `input_data` rows、`TABLE_SPECS` 及 exact-shape validation 不變；ProjectDataModel constructor／deepcopy／stage／hydrate 顯式保留此 metadata，`to_case_data()` 仍只輸出原 tables，payload builder 另外輸出 extension。全無高程時可不輸出區塊，僅開啟／顯示不產生或寫回資料。`schema_version` 維持 4，Review version 維持 2；extension 自有 version，future version 拒絕而非忽略。

DXF 完成時，同一次 `to_project_rows()` 轉換必須提供來源 member → 正式 ID 的 mapping（例如額外 typed mapping outcome，不從座標再猜一次）。這份 mapping 同時產生新 rows 與可持久化高程 metadata；不得把 D4 無 key 的 session 值或碰撞值塞入正式保存出口。Replace 移除舊幾何對應 metadata，只採本次新值；Append 保留既有正式高程，將新值映射到已避開碰撞的 ID。角撐／托梁的可持久化值隨本次 completed DXF state 保存，不把它們塞入 input_data。依 apply 時使用者確認，一個 Project 只匯入一次 DXF，首次 Append／Replace 是與既有人工／CAD 正式構件合併或取代；COMPLETED 後禁止再匯入及續作。無跨匯入批次 auxiliary 歷史，也不新增 batch/import identity。

New／清空 Project 清除高程，manual／CAD add 的新 ID 為未設定；update 同一 ID 的幾何保留高程，delete 同次移除 metadata，delete 後重用 ID 不能繼承。CAD event 不新增高程欄位或猜測 Z；Main 以已存在的個別欄位補設定。Material Spec staging 的 deepcopy 應自然保留 metadata，但須有 regression。Save／Save As／Load 的 stage／commit／projection 均包含 metadata，不新增半完成狀態。

#### W3：正式 rows 變更與 metadata 同步入口（唯讀白箱）

| 實際 code path | 現況是否增刪／改 ID | 高程 metadata 必須同步的契約 |
| --- | --- | --- |
| `main.py:1941 _commit_project_field_edit`（detail／inline 共用；`:8830 _complete_cell_edit`）及 `:1914 _validate_project_field_value` | 直接修改 Waler／Strut／Brace row；允許有效唯一 ID 重新命名 | 同筆明確 ID rename 原子搬移 old ID→new ID 的值；非法／重複 ID 不提交。一般欄位修改不清高程 |
| `main.py:1825 _commit_required_joint_settings`、`:1981 _commit_strut_jack_settings` | stage 後以同一 Strut 新 row 取代原 row，ID 不變；RequiredJoints 是設定資料，未把 Strut 切成多 member | 同 member row 替換保留高程，不把斷點設定誤當新增片段來源 |
| `main.py:9014 add_row`、`:9043 delete_row`、`:9094`／`:9119` row move | 空白 row 新增、選定 row 刪除、順序變動 | 新增未設定；刪除同次刪該值；移動按 ID 保留，不按 index 綁定 |
| `main.py:7921 _stage_cad_event`、`:8095 _apply_cad_event`；`bracing_optimizer/infrastructure/cad_builder.py:423 build_row`、`:452 map_command`、`:528`／`:569`／`:654` 三類 update | add 產生新 ID；update 替換明確目標 row 並保留 ID。未找到 CAD delete 分支 | staged add／update 同步 metadata；新增未設定、update 保留；不得虛構 CAD delete 路徑 |
| `bracing_optimizer/application/project_service.py:281 stage_dxf_review_apply`；`dxf_import/models.py:1287 to_project_rows` | 首次 Replace 換三表，Append 串接並分配避碰 ID | 同份來源→正式 ID outcome 採用高程；Append 保留既有正式值，僅本次 auxiliary 隨 DXF state 保存 |
| `main.py:655`／`:663`／`:671` property setters → `bracing_optimizer/application/project_data.py:336 replace_table`／`:348 replace_row`；`:303`／`:310` 建構／from_case_data | 可整表／單 row 替換，低階入口本身不提供來源身分映射 | 所有 caller 須提供明確同步交易；已知同 member 更新保留，新 member 未設定，刪除／改 ID 同步。無映射不得以相同座標、順序或碰巧同 ID 猜測繼承；引用未同步時由存檔前驗證拒絕，不能靜默修復 |
| `main.py:3037 _prepare_blank_project_runtime_outcome`、`:3150 _new_project`／`:3158 _reset_to_new_project`；`:3526 load_project_case`／`:3666 _adopt_hydrated_project` | New／reset 替換 aggregate；Load 採用已驗證 tables | New／清空同步清所有高程；Load 採用檔案完整 metadata，不殘留目前 Project 值 |
| `bracing_optimizer/application/material_spec_editing.py:102 clone_project_data`、`:227 stage`；`main.py:8636 _adopt_material_spec_edit` | deepcopy 後改 material_specs 及 member 的 material_spec 引用；不新增／刪除／改 member ID | 不是 member 身分變更路徑；clone／adoption 仍須完整保留 metadata，補 regression |
| `main.py:10343 _store_support_solution` → `:6063 _store_result_item` → `:3584 _stage_result_items_outcome`；`:10366 _store_waler_result`；`:10184 _apply_waler_global_result`；`:4380 _adopt_support_plan_edit`／`:5551 _adopt_waler_plan_edit` | 更新 ProjectResultModel／result items 或採用編輯後結果；未新增／刪除／改三類 input rows／ID | Solver result adoption 是保留 metadata 的驗證路徑，不是另一份 source→member mapping；單一支撐／單一圍令／全域圍令／人工結果編輯均須不丟值 |

存檔實際入口為 `main.py:8805 _complete_active_edit_before_save` → `:3636 _build_project_payload` → `bracing_optimizer/application/project_service.py:373 build_project_payload`／`:432 save_project` → `bracing_optimizer/infrastructure/project_persistence.py:688 DxfAssetManager.save_project`，serializer 另有 payload 與暫存檔重讀驗證。**新增存檔前引用驗證**：active editor 提交後，Save／Save As 在任何檔案或 DXF asset 寫入前，驗證三類 metadata 的每個 key 都唯一指向對應現有有效 member ID；不存在、錯表或歧義引用必須拒絕整次存檔並指出 role／ID。不自動刪除「多餘」records 或重配到其他 row；保留目前狀態、dirty、既有檔案、備份及 managed DXF。明確刪 row 時同步移除值是合法編輯交易，與存檔時清洗損壞 metadata 不同。

### D6：個別欄位、完成檢查與後續介面

Review 工程資料對 Waler（兩組）、Strut、Brace、CornerBrace、Beam 提供「中心高程（m）」個別欄位，Column 與背景來源不顯示。Main 只在既有 Waler／Strut／Brace detail panel 放同名欄位；metadata-backed 欄位走專用 Application edit service，而不是讓未知欄位混入 TABLE_SPECS 或把所有 row 編輯導向新服務。共用數值 parser、transaction guards 與 save 前 active-editor commit，避免顯示時寫資料。

Review 在 completion status 增加高程缺值檢查：高程 gate 只要求目前所有未排除適用構件有有效實際高程，不要求組套用歷史存在或等於個別值。全部個別設定、從未批次仍可通過；目前構件的 requires_review／無效歷史值不算有效實際值。完全無目前構件可對應的 disabled 舊記錄不列入缺值或 requires_review 阻擋，保留停用原因即可；有替代／新構件時仍須明確設定。無 key 構件當次 session 明確設定可通過，重建後需重設；身分碰撞須先修正來源，不能只重填數值。未填齊可以暫停／保存；不新增首次辨識前阻擋或自動彈窗。所有原 blocking／confirmation／coordinate gates 仍有效，純高程變更不使確認失效。舊 COMPLETED／手動 Project 的未設定值不阻止 Open、Save 或現行 Solver；本功能的必填 gate 只在 DXF 完成匯入邊界。

本次高程不加入 Solver input、不重新建立 connections、不豁免 overlap、不修改 engineering scoring。Main 純高程 edit 僅 dirty／刷新資料 projection；既有 Solver result／cache 與 XY DXF binding 保留。提供 typed value lookup（含單位／未設定）、source／Project mapping 及 changed-subject outcome，後續高程連接 change 才決定其重算、失效與容差政策。

現行 `dialog.py` 跨組問題提示含「尚未提供高程／同高程連接隔離」。高程 apply 時應調整為「可設定構件中心高程；尚未依高程區分連接對象，既有工程規則仍可能阻擋完成 Review／正式匯入。」並同步更新 `test_dxf_waler_level_groups.py` 對應文案 assertion；維持原診斷 identity、severity、問題數及 blocking assertions。這是顯示說明隨新增功能更新，不是放寬工程驗證。

## Architecture Alignment

沿用既有架構，新增資料所有權，不重構既有架構例外。

| Layer／owner | 責任 |
| --- | --- |
| Domain | 中心高程值與精度驗證，不依賴 UI／DXF／檔案 |
| DXF pure service + Review Workflow | source identity、四組 mapping、assignments、replay、snapshot、completion gate |
| Application／ProjectDataModel | 正式三類高程、個別 edit、ID mapping、payload／hydration、lifecycle staging |
| Infrastructure | 選用 JSON 區塊驗證及既有 atomic I/O，不定義中心高程工程語意 |
| Presentation | 按鈕、四列草稿、工程資訊欄位、錯誤與未設定顯示 |
| Algorithms | 本次不變；不讀 DXF 分組／新 metadata |

依賴仍是 Presentation → Application／DXF Workflow → Domain／DXF pure models。禁止 Workflow → Dialog、Domain → Infrastructure，以及 UI 自行配對來源或判斷連接。

## 風險與取捨（Risks / Trade-offs）

- 分組已交付，但顯示問題的組別集合可能包含競爭來源 → 批次只沿用 pure source-layer 查詢，補上跨組診斷不影響實際套用範圍的 regression；不能從 UI helper、用途中文或 W* 推斷。
- 同一 root 產生雙 Beam → slot 納入 identity；test 必須以兩個不同個別高程證明不串值。
- 重建或首次 Append 丟失 metadata → 每條 stage／hydrate／ID remap 路徑測試，包括本次 auxiliary 保存；不開放多次 DXF 匯入。
- 舊版可忽略選用區塊 → 保留原檔，明確不保證舊版往返；不加與需求無關的降版工具。
- 使用者可能期待填高程就能解決重疊 → proposal 與 UI 說明保留本次只建立資料的能力邊界。

## 部署與相容性（Migration Plan）

前置分組已完成，本功能在已交付的介面上整合；apply 時先確認來源查詢、完整用途 cache gate 及原 confirmation tests 仍通過。無 Project row migration、無升 schema；缺少 extension 的合法 Project 原樣開啟。只有實際設定並保存才新增高程資料。回退使用支援此 extension 的版本或原備份，不宣稱舊版會保留新值。

## 規劃狀態

原三項規劃問題均已關閉，無剩餘待確認項目：高程不進確認簽章；人工構件重用既有 replay key，subject 改變不猜配；切段等重複 identity 由通用碰撞保護處理。無 key 的 Review 投影邊界已查證並以 session 規則明確處理，不新增身分機制。

規劃階段的記憶體探查只證明現有無 key 清單邊界；apply 的新增測試另驗證高程行為，不能以當時探查取代 implementation verification。實際驗證命令與結果見 `tasks.md`。
