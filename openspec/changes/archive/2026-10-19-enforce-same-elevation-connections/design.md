# 同高程連接設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「有效高程與新建初值」、D2「先保留來源，再整合與連接」、D6「修改影響與原子採用」。
- **P1 實作前閱讀**：Review／recognition 讀 D4；來源復原另讀「D2 補充」及 [paused recovery delta](specs/paused-dxf-review-source-relink/spec.md)；Project／限制投影讀 D3；所有計算入口讀 D5；persistence／輸出讀 D7；各 task group 見 [tasks.md](tasks.md)「實作前閱讀」。
- **P2 需要時再讀**：D8 的回歸矩陣與風險；前置 `scope-engineering-result-invalidation/design.md` D1～D9；原幾何規格。沒有改演算法時可先跳過 Solver 評分與搜尋階段細節。

## 方案摘要

沿用 `ProjectDataModel.member_elevations` 與 Review `MemberElevations` 兩個階段各自的 owner，增加一個純高程必要條件。DXF 先建立不丟失來源的幾何候選清冊，恢復來源高程後才執行整合與工程判定；Main 則由 Application 重驗指定關係、重建有來源的限制，將舊／新有效事實交給既有工程修改交易。全案計算 gate 與局部影響比較分開，避免一支舊缺值使所有編輯都無法進行。

「來源清冊」是既有 source identity 與可辨識幾何的內部清冊，讓被整合的獨立來源仍可設定高程，不是額外正式構件。「限制來源」記錄 scalar 是人工還是由某 DXF member 推導；目前 rows 仍是使用者編輯的正式輸入。「高程規則證據」只說明成果曾用哪版規則與哪些有效事實計算，不取代既有合法性 verdict。

## 決策對照

| Decision | 精確規則 | 任務 |
| --- | --- | --- |
| D1 有效值／初值 | 連接 spec「同高程是必要條件」；persistence delta「構件生命週期」 | 1、2 |
| D2 早期隔離 | 連接 spec「來源與構件」「候選與方向證據」；分組 delta | 3 |
| D3 限制來源 | 連接 spec「人工與來源限制」；schema delta「選用高程關聯來源」 | 5 |
| D4 Review 重驗 | 連接 spec「既有關係」「Review 自動關係」「輔助構件」；確認簽章 delta | 4 |
| D5 全案計算 gate | 連接 spec「全案驗證」「分區」「Main 指定連接」 | 6 |
| D6 修改 effects | 連接 spec「高程修改」「修改造成同高程重複」 | 7 |
| D7 保存／歷史 | 連接 spec「歷史成果」；schema delta | 8 |
| D8 驗證覆蓋 | 所有 scenarios，尤其旁路與失敗條件 | 9 |

## 背景與已查證現況

動機與使用者決策見 [proposal.md](proposal.md)。下列是規劃時讀到的現況，不代表本設計已實作：

| 入口／模組 | 現況證據與缺口 |
| --- | --- |
| `domain/member_elevation.py` | Decimal 解析 m、保存 int mm、None 與零分開，已有 parser／formatter 可重用。 |
| `dxf_import/importer.py:convert` | Waler → Strut → Brace → CornerBrace → Column → Beam；Waler context 會影響 Strut 有限 span；source merge／suppression／dedup 早於 Review 高程恢復。 |
| `review_workflow.py:_recognize_staged`／`recognize` | convert → manual replay → association，之後才 reconcile 高程；`_commit_elevations` 只換 metadata，不重驗關係／確認。 |
| `candidate_points.py` | committed Waler pair 與候選 fallback 都可建立連接；BIM Beam 舊 crossings 只重投影 station，不能當作高程重驗。 |
| `waler_contact_face.py` | unique／competing 方向證據、接觸面與 Brace final verdict 是單向流程，需在證據建置前過濾，不能只刪最後 connection。 |
| `ProjectDataModel`／`project_domain.py` | 三類正式 rows；Beam／CornerBrace 主要已扁平化為 scalar，沒有完整來源 ownership。Main From／To 無可靠自動／人工 provenance。 |
| `ProjectService.stage_dxf_review_apply` | 已有同次來源 member→正式 ID mapping；保存的 completed DXF snapshot 不是 Main current truth，也不等於可直接重建所有 scalar 的來源契約。 |
| `ProjectDataValidator.validate` | 全案驗證幾何／材料／關係等，尚無高程；非空 From／To 驗證存在性與幾何，不能誤描述為既有兩欄總是必填。 |
| `solver_input_builder.py` | Waler 使用 non-strict domain 投影禁接點；Support 使用 stations／端型／shared context。單純沿 UI gate 無法保護直接 builder／人工重算旁路。 |
| `engineering_facts.py` | 前置已實作局部 input projection；本 change 須為 scoped copies 帶相關構件高程及已提供的限制來源，不可把構件缺高程誤當零，也不可把舊輔助 scalar 缺來源設成 blocker。 |

唯讀 R1：前置成果失效 change 已有 34/34 任務及 implementation verification，尚未封存；`main.py:_commit_project_field_edit → _commit_engineering_row → EngineeringInputEditing.prepare → stage_result_changes` 已接上修改前確認、原子採用與有 effects 才全 runtime 失效。驗證紀錄見 `tmp/scope_engineering_result_invalidation/verification.json`：focused、158 項 Solver regression、5 項實際 Tk 測試通過；全套 2,229 項為 2,220 通過／8 skip／1 error，DXF snapshot deepcopy 的 mappingproxy error 已由 apply 前模組重現。這是「已實作並執行驗證、仍有已回報基線錯誤」，不是全套全綠。`add-single-support-reoptimization` 仍 0/24，尚無 `optimize_single_support.py`／新 Dialog／Main 單支按鈕；現有 `_open_support_solver` 是原整區入口。

唯讀 R2：目前輔助欄位的正式寫入路徑如下；本 change 沿用其 mutation 政策，只確保新的來源紀錄不與實際欄位漂移。

| 入口 | 目前 code path 與寫入語意 |
| --- | --- |
| DXF apply | `candidate_points.associate_components_to_struts` 寫 beam_positions；`attach_corner_braces_to_struts` 寫四個角撐長度；`models.Strut.to_project_row → DXFImportResult.to_project_rows_with_mapping → ProjectService.stage_dxf_review_apply` 投影並採用正式 rows。 |
| Main | 支撐詳細欄位 `_commit_strut_detail_field` 及表格 `_complete_cell_edit` 均經 `_commit_project_field_edit → _commit_engineering_row` 保存；BeamPositions 與四長度皆可走此共用入口。新增 row 的預設為空 BeamPositions、四長度零。 |
| CAD | `cad_builder.lsp` 事件帶 BeamPositions；`CadEventMapper.map_command` add 經 `build_row／build_input_row`，未提供四長度時用零；update 經 `_map_strut_update` 寫入／必要時反向換算 BeamPositions、清 Associated IDs，端點改變時四長度清零，未變則保留。Main `_stage_cad_event → _apply_cad_event` 採用 staged rows，沿原 CAD 結果失效／ACK 政策。 |

本 change 不拆分：tasks 1～9 在同一階段按相依順序實施。前置狀態為接續事實，不是另設本 change 的實施階段。

## 設計目標與邊界

採純函式資格判定、可重建的衍生效果與既有 stage／commit／projection；不建立通用相依圖系統，不讓 UI 自行推導同高程或來源。只擴充工程輸入資格與 lifecycle；Algorithms 繼續收到既有幾何／stations／端型資料，不需要新增 3D 軸線或把高程當成 score。

## Architecture Alignment

沿用既有架構與 dependency direction，擴充以下 ownership：

| 層／子系統 | 責任與真相來源 |
| --- | --- |
| Domain | 純整數高程資格及明確 missing／review 狀態；不得依賴 DXF／Application／UI。 |
| DXF models／recognition／validation | WCS 候選、來源清冊、純高程 context 與幾何判定；不得讀 Tk state 或 Project 檔案。 |
| DXF workflow | live assignments、replay、重驗、確認、stage 與投影；source identity 沿用現有 keys。 |
| Application | 正式 Project 高程、限制來源 metadata、目前有效限制投影、全案計算 gate、影響計畫與成果證據 owner。 |
| Infrastructure | JSON 結構驗證與 round-trip；Excel／DXF 只呈現共同狀態，不重新判斷工程資格。 |
| Presentation | draft、來源選取、錯誤定位、修改前 effects 確認與成果狀態；不持有第二份 assignments／有效限制真相。 |

`Presentation → Application → Domain`；Algorithms 不依賴 Project rows 或 DXF。DXF 把高程／來源事實經明確 port 交給 Application；Application 不為重驗而開 GUI 或重跑整份 DXF importer。來源快照只提供固定來源幾何及 auxiliary 高程，正式 host 的幾何／IDs／高程永遠來自目前 Project。

## D1：有效高程與新建初值

重用既有 `MemberElevation`、parser、formatter，在 Domain 加小型 pure eligibility function：兩端皆 `is_set` 且 `value_mm == value_mm` 才合格；缺值、collision、requires_review 回傳明確不合格原因。Column 的 adapter 明確略過高程條件，不把所有 None 判成相等。

新建初值在可辨認的 creation boundary 設定，不在 dataclass default、任意 getter、row mapper、hydrate 或 generic replace-table 補值。manual／CAD add、新 Project 的真正新 member、fresh DXF 首次形成合格來源構件給 `0 mm`；同 member 幾何更新／rename 保留現值，刪除後同名新建給新零值。load／paused resume 缺值、changed-source／移組／人工 subject 失配、collision、無 key 續作要求重設者不能套 defaults。無 key 的首次初值也只可在 session 使用，不能藉完成匯入持久化；既有安全 gate 維持。

四組勾選、批次覆蓋與個別精度規則不改；組歷史不是 policy，不因預設零就補造「曾套用零」。純空白個別提交仍 no-op。拒絕在 getter 回傳 `value or 0`，以免載入、影響分析和保存失去 missing 語意。

## D2：先保留來源，再整合與連接

將 `convert` 的相關步驟拆成來源準備與高程相依判定兩階段，以下四步重用既有 extraction 與幾何 helper，不重寫整個 importer：

1. **無損來源準備**：按既有角色／root／layer／Waler group 建立來源幾何與可獨立辨識的候選清冊。保留整合前 constituent identities 與原幾何；單一外框的 rails、HATCH boundary、原本不足以建立 member 的來源不因此被造為新構件。
2. **恢復身分及高程**：沿用 normalized handles、manual replay key、Beam assembly／slot、CornerBrace body discriminator。先重建人工幾何 subject，再讀高程。只有相同有效 key 恢復值；集合來源必須由明確原始 provenance 證明，不能由顯示 ID、座標近似或分拆後順序搬值。
3. **隔離整合**：在原 source scope 再加有效高程分區；unknown 以不同 subject 保留，不能用 None 作共同 merge bucket。Waler 另保留 group 邊界。已證明同一來源外框的 evidence 不是獨立工程 member，沿既有合法組裝處理；不同 member 的整合必須有同高程證據。
4. **建立工程 context**：同高程 Waler span → Strut／Brace terminal relations → Waler contact face → Brace verdict → Column 原關聯 → Beam／Joist → CornerBrace／shared 等衍生投影。按現有實際依賴安排，不反向從 Brace verdict 撤銷已採用的方向證據。

純清冊不是第二份正式 model：它保留 immutable source geometry、原候選 provenance 與代表／constituent 對應，實際高程仍由 `MemberElevations` 管理。UI 使用既有工程資料高程入口，在需要時讓使用者定位整合前的合格來源 subject；不新增 raw DXF entity 高程設定，也不要求新圖層。

預設零仍可沿原規則初次去重，但不能丟掉獨立候選的來源與設定入口；個別改高程後由清冊重建，不能從已合併代表再猜分身。舊 assignment 若只對應原合併 key，只能在該 exact key 仍有效時恢復，不把它散配到 constituent。

**明確來源綁定**：整合步驟須記錄實際採用的 constituent／接觸面 evidence key → canonical assignment key，不由 handles 包含關係、座標、顯示 ID 或順序事後猜配。`MemberElevations` 仍是唯一高程真相；綁定來源不另持有有效數值，正式構件、其 envelope／terminal／candidate evidence 均讀 canonical owner。改正式構件只改一筆 assignment。選取合格來源候選並明確改值時，須在同一 staged command 分離該來源及已證明的剩餘來源，保留雙方有效值並重建關係；空白及數值相同的 no-op 不分離。此使用者明確命令不等於載入時自動分配舊集合值。無證明、碰撞、移組或 changed fingerprint 的來源不得藉綁定解除原安全 gate。

**修改後重複的保護**：已存在於 active engineering collection 的兩個獨立 members，後續改高程不能因重跑 dedup 而消失。workflow 把需保留的既有 source subjects 傳入本次 staged consolidation；Pause 保存同一批既有 source keys 的獨立身分清單，Resume 照 keys 驗證，不能藉改高程或重開檔案自動合併。它不是新增 display ID／切段 discriminator。初次等價 boundary 整合則維持原行為。

不同平面 source lines 仍可作 CornerBrace occlusion 證據，模板資格仍看原條件；此兩條不走工程 eligibility filter。其「證據」與「可連接對象」使用不同 typed context，避免把放行證據擴張成放行連接。

拒絕替代方案：只在最後 connection 過濾、將 Waler group 當高程、先 destructive dedup 再恢復、用 DXF Z 自動補高程，皆不能保護來源或違反需求。

### D2 補充：changed-fingerprint 來源幾何配對（已選 A）

復原先沿既有正式 WCS 工程線配對。若高程待確認使接觸面／延伸端點失效而無法匹配，可由既有 `source_geometry` 證明原始來源：只針對同角色、完整且相同的 normalized source handles 集合，以及相同來源圖層／有效用途組別，逐一比較各 root 的全部原始幾何。點須有限、closed／entity type／layer 與幾何段數一致；開放線可反向、封閉輪廓可循環起點及反向，全部頂點誤差不得超過既有 recovery geometry tolerance。每段證據一對一使用，缺段、額外段、移動超限、移組或不完整／非法證據均不提供此備援。不得以相同 handle、子集合、顯示 ID、來源中心線代表值或放寬容差猜配。

`review_recovery` 仍管理 member 候選優先序、一對一使用及原 ambiguity 邊界，原始幾何 helper 只提供可追溯的幾何誤差，不寫入 workflow。兩次 matching（replay 前／後）皆使用同一證據規則。此證明僅用於來源復原，不移轉舊高程／source bindings、升級 confirmation 或採用連接效果；changed fingerprint 的高程仍 requires_review／disabled，沒有明確新設定前不填零、不建立正式關係。僅新增無關圖層可準備復原，實際來源位移或多解仍拒絕；失敗／取消不修改 live state。

沿用已保存的原始來源幾何，不新增持久化格式或第三方依賴，也不把 DXF Z 當工程高程。此配對證據權限與工程同高程資格分開。

## D3：人工 scalar 與可追溯 DXF 限制

新增 Application 管理的選用 `engineering_constraint_sources`，自身 `format_version: 1`；不改 rows。它保存本次 DXF apply 的明確 mapping，以及逐 host、逐欄位／contribution 的人工或自動來源證據。具體 typed records 至少含：

- host role／正式 ID、輸出欄位／端別、已記錄的來源種類 `manual` 或 `dxf`；沒有紀錄的既有 scalar 直接採用目前欄位值，不補造來源、不標成待確認。
- DXF contributions 的 source role／既有 source key、必要 assembly slot／repair key、來源幾何及有效 auxiliary 高程查詢依據、必要 Waler 正式引用；只保存實際重建所需 facts。
- 已 materialize 的輸出摘要，供既有編輯交易同步／替換來源紀錄，避免過時自動資料覆蓋目前 row。已提供 metadata 的結構驗證維持，不以補造 unknown blocker 處理缺省資料。

`BeamPositions` 可多個 contributions；重疊 station 必須保留多個來源的集合，再按既有去重函式投影，刪除一個來源不能刪掉另一個仍有效的人工／自動 station。四個 corner scalar 保留原既有選擇／聚合規則，先排除不合格來源再重算，不能減去舊值來猜剩餘值。`ColumnPositions` 不增加高程 gate。

DXF apply 用同次 `to_project_rows_with_mapping` 的顯式結果，把 formal hosts／Waler refs 與 auxiliary source keys 對齊；不把 runtime S1 當成 Project S1。fresh apply 建立來源紀錄及固定來源 facts，Append 不更動既有人工 Project。Main 後續改 host 時只以當前 rows／高程重算這些 contribution，不重開 completed Review，不從舊快照覆寫 Main truth，也不把自動連接規則延伸成 Main 自動換 Waler。

既有數值欄位的有效人工編輯把該欄位完整 draft 當成 host-plane 輔助條件，同次替換該欄位的 active 自動 contributions。未附來源的舊值不需要重新指定；相同數值提交沿原 no-op，不為解除不存在的 blocker 而回填來源或新增提醒。CAD add／update 沿 R2 的現有寫入／清零語意同步相關紀錄，不能留下舊自動 contribution 在之後重建時復活已改值或已清零條件；不改 CAD 的成果失效或 ACK 政策。

使用者決定的相容政策：缺少 `engineering_constraint_sources` 的既有非空 BeamPositions／四個角撐長度原值保留，照常參與既有數值／範圍驗證與計算，不做高程資格檢查、不建立 unknown blocker、不要求重新指定。理由是 Main 中托梁／角撐位置屬輔助條件，舊檔缺來源或其高程不影響計算資格。刪除 legacy 唯一來源證明／恢復及 unknown 待確認流程；不得從 Associated IDs 或舊快照追猜來源。新 DXF apply 仍寫入可追溯紀錄，只有明確記錄的 DXF contributions 隨 host 高程／幾何／指定 Waler 重建；失效者撤銷有效輸出並保留原因，不動未附來源的舊 scalar。空欄位／零角撐長度維持無額外限制，合法 Beam station 0 仍是位置。

反對以 `AssociatedBeamIDs` 單獨作來源證據：它缺少正式 mapping、幾何與貢獻拆分，不能證明數字未被人工修改。

## D4：Review 關係、人工決策與確認

所有重建共享相同高程 context，包括 fresh／resume／source recovery、候選點提交、manual endpoint／CAD line／Waler formalization／contact-face／corner repair、排除／復原與座標投影。保留 WCS canonical truth；局部座標只投影。

| 入口 | 高程介入點與需撤銷的舊效果 |
| --- | --- |
| Waler contextual span／terminal relation | 在 nearest／unique／competing 與 side evidence 前篩選；手選 pair 也要檢查。 |
| CandidatePointBuilder／候選點提交 | 每個 host 的同高程候選先過濾，再作 XY 合併；不把全圖同 XY 視為同一工程點。 |
| Brace resolver／Waler contact face | 保持 direct／outward、250／600 等原門檻與唯一性；任一端失效整支不正式，禁止半端禁接點。 |
| Double support | 候選與已接受 pair 都驗證；pair 無效撤銷 shared effects，保留人工接受記錄待確認。 |
| Generic Beam crossing／Brace contact | 原有限／角度／gap 規則加資格，不將 Brace contact 寫入 Strut stations。 |
| BIM Joist | context reference 加有效高程，重驗舊 crossings 與兩 slot pair；不只重投影；保持 518±5、midpoint±2、endpoint-face 原規則，無效不作 generic fallback。 |
| CornerBrace attachment | target／Strut／Waler 三者同高程；模板／遮蔽證據按 D2 例外。 |
| Column | 既有 nearest／斷面／exactly-two repair／第三競爭者規則維持，不按高程擴配。 |

自動關係可重配；明確人工 member target 失效保留原 decision、原因及來源為 requires_review，撤銷 effective relation，不能任選替代。人工只畫幾何起終點者沿原 replay 推導 member identity，不能擅自改成永久 target lock。

修改 commands 在副本重新建立高程→關係→diagnostics→confirmation→projection，再一次採用，避免高程新值配到舊世界結果。無效／stale／取消丟棄副本，signature 不得只靠 UI 手動取消勾選。確認 payload 加明確 rule version、有資格的整數值與相關關係 facts；paired assembly 包含每個 slot。保留現有其他 facts／group discriminator，排除組歷史與草稿；舊無高程 signature 不直接升級。

## D5：全案計算 gate 與局部有效事實分離

在 Application 的 `ProjectDataValidator` 增加正式構件高程、指定關係、已記錄可追溯 DXF 關聯及同高程 duplicate 檢查並回傳可定位 issue；未附來源的既有輔助 scalar 照原值驗證，不新增來源／高程 gate。Main `validate_data()` 與各計算 facade 共用同一完整 validator；所有公開 builder／use-case／人工重算邊界在取得計算 input 前不得接受未驗證 Project。先依前置 lifecycle flush pending row/detail/elevation editor 及確認，之後才全案驗證與建立 snapshot。Waler／Strut／Brace 本身缺高程仍阻擋，不能套用輔助條件例外。

不可把完整 gate 硬塞進每個內部 fact helper。工程修改需容許暫時 invalid Project；`engineering_facts` 的 scoped copies 必須附相關 metadata，使用同一純關係 eligibility／限制投影，但不執行全案 gate、不搜尋，必要時回傳具 scope 的 unknown facts。計算用的公開路徑則必須 gate；若為重用而抽取 private prepared-input helper，它不能成為略過 gate 的另一個公開計算入口。

Waler builder 不能再以 `to_domain(strict=False)` 當作高程檢查：正式禁接點必須來自目前有效同高程關係，Brace 全端原子性亦適用。Support 與 Waler builder 消費 stations／corner fields 時，未附來源的既有值直接沿用，僅可追溯 DXF contributions 先依 D3 重建；不要求所有 scalar 都有來源。對有填 From／To 的 ID 檢查高程；原本可留白規則保持，不藉本 change 新增必填。Main 高程修改保留 ID 不重選。

同高程 duplicate 使用原同角色幾何比較規則；共用其 pure comparator 與既有具名 geometry policy，不新增高程 tolerance，也不從 UI 複製一套 comparator。不同高程不算該工程 duplicate；改高程後同高程重複可保存但不能通過 gate。

計算 gate 覆蓋清單：

1. Main 驗證按鈕、單根／全域 Waler、Support zone，皆檢查全案正式構件高程／指定關係；舊輔助 scalar 缺來源或其高程不影響計算資格。
2. `SupportInputBuilder` build_one／all／zone 等公開計算路徑、`WalerInputBuilder.build_all`、Application optimize entry。
3. Support／Waler 人工編輯初始化取得當前可重算 context、draft 重算及 Confirm 時再 stage；只看舊結果不需進 editor。
4. cache 命中前與正式新結果採用前使用當前 input／snapshot guard；不藉 cache 規則要求舊輔助 scalar 補來源或通過高程資格檢查。
5. `add-single-support-reoptimization` 若已存在，其啟動／套用與 same-rule gate 整合；若尚未實作，留下明確共用入口契約及測試，不代做該 change。

不得以 selected member、scoped zone 或 `strict=False` 取代使用者要求的全案檢查。不同高程 Zoning 不加 gate、不拆分，原方向／排序／Jack 約束保持。

## D6：修改影響與原子採用

以完成後的 `EngineeringInputEditing` impact plan 增加 elevation draft／metadata 變更，不能只呼叫目前 `stage_member_elevation_edit` 然後局部更新 UI。先 stage 高程→重驗固定指定關係／來源 constraints→比較有效事實→準備 result effects；有 effects 才在 Main 彈修改前確認。

有效 facts 包含**連接是否具備工程資格**，不只有長度／材料文字／去重 stations；因此同一 S1／W1 ID 因不同平面失效，仍能使真正相依布局失效。raw elevation 數字不直接加入所有 layout hash：無關孤立 Waler 改高程，若其有效工程輸入完全相同，不該僅因數字改變刪布局。分開記錄 raw 高程確認事實、有效 layout facts、整體 assessment facts。

| 修改效果 | 正式結果政策 |
| --- | --- |
| Strut 必要連接資格／端型、有效梁柱 stations、角撐限制或 shared 契約改變 | 清該布局；按前／後 shared closure 清共同單位，不清其他普通支撐。 |
| Strut／Brace 對 Waler 的有效關係或禁接點集合改變 | 比較舊／新相關 Waler 的有效 facts，只清確實變動者的全部方案，包含隱藏／人工。 |
| 只影響整體評估／搜尋適用性 | 布局保留、撤銷對應結論，沿前置部分成果語意。 |
| 只有高程數字變化，所有有效關係／約束／布局／評估 facts 不變 | 正常 dirty、更新工程確認事實；不憑 raw elevation 全刪，不自動升級歷史成果。 |
| 新值使兩個既有 members 重複 | 保留 IDs／rows；建立 duplicate issue 及相依效果，不自動合併。 |

effects confirm 內容、未知人工來源標示、hidden plans、stale token、取消、計算時間與部分結果均沿前置 change。接受且有成果 effects 才全 snapshots stale、取消全部 running、清兩類 cache；沒有 effects 不另設 scoped cache policy。沒有成果 effects 時也須沿前置模態編輯／snapshot 序列化，不能讓較舊的開啟 Solver 採用不相容資料。

before／after impacted facts 必須同時計算，不能只沿新 Waler refs 找影響。rename 同次改寫新 metadata 的正式 refs 及成果證據，歷史來源文字不全文替換。高程純修改不影響 original DXF fingerprint、managed source 或 XY binding stale；工程關係失效是另一種狀態。

接受後重核 subject、revision、相關 facts 與展示的 effects；改變需重新摘要／確認。prepared outcome 一次採用 Project／來源 metadata／結果／lifecycle／cache effects／dirty。commit 後 projection 失敗沿現有 stale guard，不部分 rollback。

## D7：保存、相容與歷史成果

不改 schema 4、Review 2、input rows 或既有高程區塊 v1。新增選用 `engineering_constraint_sources` v1 與結果的 `elevation_rule_evidence` v1；Review 的來源清冊可從來源重建，只有高程 assignments 及必要「既有獨立 subjects」keys 需要 durable 保存，不序列化整份重複幾何 cache。新 metadata 的嚴格驗證納入既有 decode／encode／pre-save 邊界；遇未知版本／非法引用／矛盾輸出拒絕，不能丟掉 metadata 繼續。

高程區塊可另含選用 `source_bindings` v1，保存 D2 已證明的來源 key、角色、組別與唯一 canonical owner 引用。owner 必須引用現存 assignment，禁止鏈結、循環、重複來源及同一來源同時保存獨立有效數值；續作須以目前 provenance 重驗，不能把無綁定的舊集合 assignment 自動拆配。來源幾何清冊仍由 DXF 重建，不保存第二份幾何或數值真相。

`elevation_rule_evidence` 以與前置 lifecycle 一致的實際保存單位管理（Waler 各布局；Support 各 physical lane／shared 同次採用），包含 rule version、目標正式 refs 與有效工程輸入 signature。它不是每次比較 raw absolute elevation 的 hash；高程改變但有效 layout facts 相同時可依 D6 保留適用性。證據建立的依據來自通過新 gate 的正式計算事件，Open／Save／單純 validate 不建立。原先沒有證據的布局仍無證據。

缺 metadata 的舊 Project 可開啟且 clean，Waler／Strut／Brace missing elevations 不補零且仍阻擋計算；未附來源的非空 auxiliary scalar 保留並照原值計算，不建立來源待確認／高程 blocker。歷史 result verdict／score 原樣保留，另顯示「尚未依高程規則驗證」。未驗證成果狀態與舊 scalar 計算資格是不同概念，不投影成新 engineering invalid verdict，也不藉 Open／Save 清掉原結果。

UI、materials／summary、preview、Excel、DXF、圖片共用結果狀態投影；與原逐構件合法性／partial lifecycle 分開。既有可見性選擇及輸出衝突 gate 維持，不為歷史未驗證新增匯出確認。新計算或人工重算失敗不改舊證據／結果；成功僅更新實際採用範圍，人工工程 invalid 可確認保存的既有規則保留。

部署順序：前置高程輸入已完成 → 相關成果失效完成驗證 → 本 change 按 tasks 實作 → 專項及回歸 → 同步 specs／封存。沒有批次舊檔 migration。保留既有 persistence backup／atomic replace；本 change 不承諾舊版程式讀懂新 metadata，回退需使用原備份，不由舊程式刪新資料「修復」。

## D8：驗證策略與風險

| 風險／情境 | 驗證與緩解 |
| --- | --- |
| 高程太晚介入造成不可逆來源遺失 | source merge／HATCH／一般去重各測同組／跨組、等值／差 1 mm／unknown；初次零值仍能找到獨立來源設定；重新辨識／無 cache 續作來源不丟失。 |
| 初始化吞掉舊缺值或安全 blocker | fresh／load／resume／rename／delete-readd／CAD add／source recovery 分開測；collision／no-key／移組／dormant 不被零解除。 |
| 舊 pair／side evidence 偷渡 | committed pair、BIM crossing、unique／competing、Brace 任一端、shared accepted pair 全列 revalidation 測試，保持原單向判側與原子性。 |
| scalar 與來源 drift | Append ID collision mapping、Main／CAD 寫入後舊自動紀錄不復活、相同 station 多來源、舊 scalar 無來源照常計算、host 幾何更新、正式 rename／delete 及已提供 metadata 的保存引用驗證。 |
| 全案 gate 破壞正常逐次編輯 | 用無關缺值資料測 editing／Save 可用；每個公開求解與人工重算旁路反而必須失敗，不以 scoped copy 掩蓋。 |
| 修改清錯成果／未先確認 | hidden／manual／unknown origins、old＋new dependencies、shared closure、只有整體失效、無 effects、cancel／stale／projection failure、worker 晚到皆測。 |
| 原工程規則被偷偷放寬 | 同高程基線回歸保留所有原幾何／材料／Jack／search 邊界；Column、跨高程模板及 occlusion 例外獨立測。 |
| 舊結果被重算或自動背書 | Open／Save／validate 前後 pieces／verdict／score／時間／dirty 比較，UI＋export 同一未驗證投影。 |

既有最接近測試包括 `test_member_elevation*`、`test_project_member_elevations`、`test_dxf_member_elevations`、`test_dxf_input`、`test_dxf_bim_joist_recognition`、`test_dxf_waler_contact_face_recognition`、`test_dxf_corner_brace_*`、`test_double_support`、`test_project_validation`、`test_solver_input_builder`、`test_plan_editing` 與 `test_engineering_*`。新增行為測試與每組實作一起完成；架構檢查與 Solver 回歸在末段執行，planning validation 不代表功能驗證。

## 尚未決定事項

沒有待使用者決策的產品問題。pure helper 的名稱與內部 dataclass 欄位排列可在不改以上契約下決定；若無法用既有 source keys 保護清冊／獨立身分，屬設計衝突須回報，不能任意新增 discriminator 或補零。舊輔助 scalar 無需追猜／補證來源，直接沿用是已確認規則，不是待處理缺口。
