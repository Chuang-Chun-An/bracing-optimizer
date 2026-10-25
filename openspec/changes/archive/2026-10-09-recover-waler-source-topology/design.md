# 圍令來源拓撲復原技術設計

## 閱讀導航

- **現在必讀**：Decision 1「在 recognition／geometry 邊界新增純拓撲復原服務」、Decision 2「由既有 envelope extractor 主持 authority order」、Decision 3「`5.0 mm` 只建立 topology-only closure」、Decision 4「以完整 source scope 判斷唯一性」。
- **修改資料模型或 Review 顯示時必讀**：Decision 5「typed provenance 是 single source of truth」。
- **新增或調整 fixtures 時必讀**：Decision 6「合成邊界測試與 production fixture 分層」、Decision 7「全圖面 characterization 是 production integration gate」。
- **修改 Resume／人工正式化時必讀**：Decision 8「有效 manual repair 優先並提示現已可自動辨識」。
- **遇到 persistence／Solver 疑慮時再讀**：「Architecture Alignment」與「Backward Compatibility／Persistence」；本 change 不修改兩者 contract。
- **可先跳過**：`dxf-waler-engineering-line-repair` 的 UI 細節、Solver 文件與材料分段算法；只有發現現有 regression 時才需追查。

## 方案摘要

```text
_GeometryGroup / exact source scope
        ↓
existing candidate recognition
        ↓
extract_waler_envelope_facts()
  1. qualified HATCH / MLINE exterior
  2. exact connected contour
  3. pure Waler topology recovery (<= 5.0 mm junction closures)
  4. existing recognized-component / local fallback
        ↓
WalerEnvelopeFacts (single envelope truth + recovery provenance)
        ↓
existing width assessment / contact-face finalization / Review lifecycle
```

本設計不建立「另一套 Waler」。Topology recovery 只補足來源外框是否連通的證明；outer faces、axis、width 與下游 contact face 仍由既有 `WalerEnvelopeFacts` contract承接。

## 決策對照

| Decision | 影響的 Spec Requirement | 對應實作 Task |
| --- | --- | --- |
| Decision 1：純拓撲復原服務 | `dxf-waler-source-topology-recovery`「來源範圍內的完整幾何才能建立復原候選」 | Task 1：建立 pure recovery model／service |
| Decision 2：既有 extractor 主持 authority | 「復原 authority 必須位於可靠來源之後與局部 fallback 之前」；contact-face modified Requirement | Task 2：整合 envelope authority 與 candidate projection |
| Decision 3：`<= 5.0 mm` topology-only closure | 「有限缺口只能補足唯一外框拓撲」 | Task 1、Task 3：邊界與幾何安全測試 |
| Decision 4：whole-source 唯一性 | 「多解、衝突或證據不足必須保守失敗」 | Task 1、Task 3：ambiguity／ordering tests |
| Decision 5：typed provenance 單一真相 | 「復原結果必須保留來源與缺口 provenance」 | Task 2、Task 4：Review projection／lifecycle tests |
| Decision 6：獨立 production fixtures | 「Y29 第一層 W3、W4、W6 與 W7 必須以獨立圖面驗證」 | Task 5：Y29 第一層與既有 fixture regression |
| Decision 7：全圖面 characterization gate | 「正式 fixtures 的既有來源結果不得意外改變」 | Task 1.4：四圖面全 Waler source 比對與stop gate |
| Decision 8：有效 manual repair 優先 | 「same-fingerprint Resume 保留人工正式化」 | Task 3.4：replay precedence與Review提示 |

## Context

動機見 `proposal.md` 的 Why。現行 `dxf_import/waler_contact_face.py` 已是無 Presentation、Project、persistence 或 Solver dependency 的 pure recognition module，並由 `extract_waler_envelope_facts()` 統一產生 `WalerEnvelopeFacts`。一般 LINE／POLYLINE 的 `_make_hypotheses()` 需要兩條 longitudinal rails 的兩端各有 connector path；connector graph 的 node identity 使用 `NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6`，因此 W3／W4／W6／W7 的微小端點缺口會使 envelope unresolved。

`dxf_import/importer.py` 先把非 INSERT 的 related LINE 依既有 group contract 合併，接著 `_candidate_from_group()` 可由平行線建立 provisional candidate，再由 `_characterize_waler_candidate_envelope()` 以整組 raw segments建立 envelope facts。HATCH 另以 `qualified_exterior_faces` 進入相同 extractor；直線 MLINE 也提供 qualified faces。這些既有入口足以承接新 authority，不需要改變 DXF reader 或 Review transaction。

現行 Waler-role root `INSERT` 不會進入 Strut／Brace／Joist BIM path；只在 generic parallel pair已成立時，透過 `recognized_component_faces` 取得窄幅 component-envelope fallback。本設計維持這個角色邊界，新增的是 Waler 自己的 whole-source topology recovery。

### 本 change 的名詞

- **exact source scope**：Importer已建立的一個Waler recognition subject及其exact handles；是復原可見幾何的最大邊界，不等同整個layer或drawing。
- **topology-only virtual closure**：只表示兩個來源boundary terminals在`<= 5.0 mm`內可視為同一外框junction的runtime fact；它不是DXF線段，也不是實體face。
- **recovered envelope**：兩條outer faces與兩端terminal evidence均由來源支持，只在junction continuity上使用virtual closure，且whole-source結果唯一的envelope。
- **authority tier**：來源證據的優先層級；較高層成功或多解時，較低層不得覆寫或繞過。

## Goals / Non-Goals

**Goals:**

- 在pure recognition層建立可獨立測試、deterministic的Waler topology recovery。
- 讓LINE group、open LWPOLYLINE及Waler-role root INSERT共用相同whole-source安全條件。
- 維持`WalerEnvelopeFacts`、正交寬度與contact-face finalization作為下游唯一contract。
- 保留exact handles、original segments與virtual closures，使Review可追溯。

**Non-Goals:**

- 不建立通用CAD heal engine，也不自動修改DXF vertices。
- 不重用Strut BIM centerline／corridor算法作為Waler winner selection。
- 不重新設計`_merge_related_line_groups()`或把既有`50 mm endpoint_tolerance_mm`改成本change的gap boundary。
- 不讓recovery直接決定support side、formal connection或Project row。

## Decisions

### Decision 1：在 recognition／geometry 邊界新增純拓撲復原服務

新增package-internal `dxf_import/waler_topology_recovery.py`。它只依賴`dxf_import.geometry`、`GeometryTolerances`與自身immutable dataclasses，輸入單一source scope的normalized WCS segments，輸出以下typed outcome：

- `not_applicable`：沒有合格recovery hypothesis，可繼續既有fallback；
- `recognized`：只有一個幾何唯一、完整的recovered envelope；
- `ambiguous`：有多個不等價且完整的recovered envelopes，必須阻擋降級；
- 每個recognized／ambiguous interpretation包含source-supported outer faces、terminal evidence、evidence indices與`WalerVirtualClosure`序列。

服務不接收Strut／Brace、Review state、candidate ID或UI資訊。它也不產生formal contact face。這維持Architecture中`member source geometry + applicable immutable context → pure recognition outcome`的方向，且避免把gap matching散落在Importer與Presentation。

**Alternatives considered**

- 直接把`_connector_path()`的node tolerance從`1e-6`改成`5.0`：拒絕，因為會把numerical identity與recognition repair混為一談，所有exact contour判定都會被靜默放寬，也無法保留closure provenance。
- 把全部邏輯繼續塞入`waler_contact_face.py`：拒絕；該檔已同時負責envelope、terminal relation、contact resolution與overlap，新增獨立pure service可保持單一責任，且不需要公開新package API。
- 建立跨角色通用BIM heal framework：拒絕；目前沒有足夠共用contract，且會超出Waler scope。

### Decision 2：由既有 envelope extractor 主持 authority order

`extract_waler_envelope_facts()`繼續是envelope authority的單一入口，依序處理：

1. `qualified_exterior_faces`（既有HATCH／MLINE）；
2. 既有exact connected-contour hypotheses；
3. 新的Waler topology-recovery outcome；
4. 既有`recognized_component_faces`／local compatibility fallback。

若第3層回傳`recognized`，extractor將interpretation轉成既有`WalerEnvelopeFacts`，並設定`provenance_kind = "topology_recovered"`與typed closures。若回傳`ambiguous`，extractor立即建立`WALER_ENVELOPE_AMBIGUOUS`，不得進入第4層；若為`not_applicable`才繼續既有fallback。

`_characterize_waler_candidate_envelope()`仍負責把唯一fact投影回`_Candidate`。當fact provenance為`topology_recovered`時，candidate的stable `recognition_method`改為`waler_source_topology_recovery`，並在Waler dedup priority中置於`closed_outline_axis`之後、`parallel_edges_midline`之前。HATCH／MLINE與exact closed outline的method保持原值。

**Alternatives considered**

- 在Importer進入`_candidate_from_group()`之前新增第二條Waler pipeline：拒絕；W3／W4／W6／W7已能建立provisional candidate，另開pipeline會複製candidate、length gate、dedup與diagnostic流程。
- Recovery成功後直接建立formal Waler：拒絕；這會繞過既有width assessment與contact-face finalization。

### Decision 3：`5.0 mm` 只建立 topology-only closure

在`GeometryTolerances`新增`waler_topology_recovery_gap_mm: float = 5.0`。此欄位是具名DXF recognition tuning；不使用`endpoint_tolerance_mm`、`collinear_tolerance_mm`或`NUMERICAL_GEOMETRY_PRECISION_MM`代替。

Recovery以同一rail pair的low／high terminals分別尋找來源支持的transverse connector path。只有允許類型的每個junction距離`<= 5.0 mm`時才產生closure；內部graph仍使用numerical identity，不自動heal connector-to-connector裂縫。Closure record保存兩個原始WCS點、距離與所屬terminal side。非零但`<= 1e-6 mm`的差異仍視為numerical identity，不需另記repair。

允許的junction只有：

1. 不同來源segment之間的longitudinal rail endpoint與其對應terminal-boundary endpoint，且兩者共同完成同一個外框角點；
2. 同一open POLYLINE的首尾點，但首點與尾點各自相鄰的實體segment必須分別是合格longitudinal rail與對應terminal boundary，方向可反轉，且閉合後只完成同一個外框角點；
3. LINE group中與前兩項幾何等價、仍位於同一exact source scope的corner junction。

不允許把endpoint接到長邊或端板的中段投影點，不允許rail-to-rail、terminal-to-terminal、connector-to-connector內部裂縫，也不因「同一POLYLINE首尾距離很近」就任意閉合。缺少整條terminal boundary、需要延長longitudinal face增加coverage，或closure會形成branch／self-intersection時一律不合格。

W3 source `19C7DB` 是第2類：首點`(1391891.246779215, 320129.980719513)`的下一段是左側端板，長約`399.980719 mm`；尾點`(1391891.000000000, 320130.000000000)`的前一段是上方長邊，長`28436.000000 mm`；兩點距離`0.247531246839 mm`。因此缺口位於左上corner junction，不在長邊中段，這是原規則的明確化而非擴張。

Outer faces、provisional axis、longitudinal range與source width全部從原始source-supported rails計算。Virtual closure不加入`evidence_segments`，而是保存於獨立欄位，避免後續把它誤當實體線。

**Alternatives considered**

- 使用現行`endpoint_tolerance_mm = 50.0`：拒絕；尺度遠大於已接受來源的缺口，可能跨接detail或相鄰component。
- 將來源endpoint snap到共同座標後再跑舊算法：拒絕；會產生第二份被修改的source geometry，增加extent、width及provenance drift風險。
- 以gap相對構件寬度的比例決定：拒絕作為本次初始設計；W3／W4／W6／W7已有明確絕對drafting noise，比例規則會增加尚未驗證的工程假設。

### Decision 4：以完整 source scope 驗證唯一性，不以最短 gap 排名

Pure service先使用既有方向、minimum length、projection overlap、width與slenderness gates產生rail-pair hypotheses，再要求兩端均有source-supported connector path。每個hypothesis完成下列檢查：

- 只使用呼叫者提供的同一source scope；
- 每個closure符合`<= 5.0 mm`；
- boundary graph形成單一無branch、無self-intersection的component envelope；
- 主要boundary evidence不支持另一個competing complete component；
- 內部detail可以保留，但不參與outer-face選擇。

幾何等價hypotheses先canonicalize／deduplicate；剩餘interpretations沿用既有containment與overlap語意區分唯一、可分離或ambiguous。排序只用於deterministic輸出，不是winner criterion。相同source geometry的entity order、segment direction與polyline traversal不得改變status。

**Alternatives considered**

- gap總長最小者勝出：拒絕；它只是幾何接近度，不能證明實體component identity。
- 最外側／最寬envelope勝出：拒絕；跨component raw min/max會製造假envelope，且與現行contact-face spec衝突。
- 一發現局部合法pair就first-fit：拒絕；無法整體檢查branch、detail與competing envelope。

### Decision 5：typed provenance 是 single source of truth

新增immutable `WalerVirtualClosure`，並在`WalerEnvelopeFacts`增加預設為空tuple的`virtual_closures`欄位。`WalerEnvelopeFacts`是recognition／finalization期間的single source of truth；`_Candidate.recognition_method`、non-blocking `WALER_TOPOLOGY_RECOVERED`訊息與Review顯示文字都從同一fact投影，不各自重新計算gap。

`WALER_TOPOLOGY_RECOVERED`訊息至少列出exact handles、closure count及每個closure的WCS endpoints／distance。這是info而非confirmation override；真正的blocking state仍由envelope outcome與後續contact finalization決定。成功recovery不得清除無關的overlap、terminal identity或contact-side問題。

Pause／Resume或source restore不持久化closure為新的工程資料；Importer從managed DXF與目前active source重新建立facts。若既有Review serialization會保存recognition method／messages，將其視為projection並受fingerprint重驗，不新增Project schema欄位。

**避免雙重 truth**

- 原始source geometry：`SourceGeometry`／`_Primitive`，永不被closure覆寫。
- Envelope truth：`WalerEnvelopeFacts`。
- UI／Review文字：只投影fact，不再量測。
- Formal contact line：既有contact-face finalization outcome；recovery不直接擁有。

### Decision 6：合成邊界測試與 production fixture 分層

Focused unit tests直接測pure service及`extract_waler_envelope_facts()`：`< 5.0`、`= 5.0`、`> 5.0`、缺少整條terminal、branch、兩個完整interpretations、內部detail、permutation invariance、virtual closure不改width。Pipeline tests驗證candidate method、info provenance、dedup priority與既有contact-face contract。

Production fixture tests使用`tests/sample_dxf_assets.py`既有`Y29_FIRST_FLOOR_DXF_PATH`，以使用者已建立的layer-role mapping辨識exact handles：

- W3：`19C7DB`，open LWPOLYLINE首尾gap約`0.2475 mm`；
- W4：`16A3E5`、`19C45E`、`19C493`、`19C619`，兩個corner gaps各約`0.021250 mm`；
- W6：`16A3E7`、`16AA74`、`19C33B`、`19C33C`，corner gap約`0.019508 mm`；
- W7：`16AA71`、`16AA72`、`16AA73`、`19C33A`，corner gaps約`0.008952 mm`與`1.5 mm`。

測試以source identity與envelope blocker為主要assertion，不只依W編號；W編號可能受其他候選排序影響。另明確載入`Y29_test.dxf`驗證兩份fixture path／fingerprint及既有結果互不覆寫。

### Decision 7：全圖面 characterization 是 production integration gate

Pure recovery service完成、但尚未接入production extractor前，必須以同一份layer-role mapping與exact source identity，對Y05、Y1A、`Y29_test.dxf`、`y29第一層.dxf`的每一個Waler來源建立before／after矩陣：

- before是未啟用topology recovery的現行`recognized／ambiguous／unresolved`分類；
- after是以`5.0 mm`具名boundary執行candidate recovery後的同一分類；
- 每一個`unresolved → topology-recovered`項目必須列出fixture、exact source handles、每個closure的兩端WCS座標與距離；
- 任何classification、envelope identity、outer faces或source grouping變化都算「來源改變」，不只計算成功recovery。

初始預期變更集合是W3 `19C7DB`與W7 `16AA71／16AA72／16AA73／19C33A`。Characterization 另找到W4 `16A3E5／19C45E／19C493／19C619`的兩個約`0.021249936 mm` closure，以及W6 `16A3E7／16AA74／19C33B／19C33C`的一個約`0.019508121 mm` closure；使用者已明確接受W4、W6。因此允許進入production integration的最終集合是W3／W4／W6／W7。若還有第五個來源改變，Task必須立刻停止並輸出完整差異，不得繼續extractor integration、不得更新expected result把差異合理化，也不得由實作者自行接受。

### Decision 8：有效 manual repair 優先並提示現已可自動辨識

現行same-fingerprint Resume有兩條路徑：同一執行階段若仍有matching `initial_world_result`，Review直接還原該記憶體結果而不重跑recognition；重新啟動後則先由Importer重新辨識，再從保存state重播manual overrides。冷啟動路徑中，若新結果已是`formal/automatic`，現行`is_waler_engineering_line_repair_eligible()`會拒絕`manual_repair`重播，caller把它列入`needs_review`並保留自動結果；若新結果仍是`provisional`，人工正式化可成功重播。

本change選擇保留人工正式化結果：對same-fingerprint、exact source identity唯一、未被排除且人工工程線仍通過目前幾何驗證的已保存`manual_repair`，replay SHALL 成功套回formal result，即使fresh recognition已得到`formal/automatic`。自動結果不得靜默覆寫人工工程線。

當fresh recognition顯示同一來源現已可由topology recovery自動辨識時，Review另投影非阻擋提示：「此圍令現已可自動辨識；目前仍保留先前人工正式化結果。」提示必須來自本次fresh automatic fact，不能只因存在舊message推定。記憶體直接還原且沒有fresh recognition時不虛構提示；下一次實際重辨識時再判定。

這個precedence不放寬既有安全條件：fingerprint不符仍不得Resume；source identity缺失或不唯一、來源被排除、人工端點無法通過目前validation時，仍分別依既有disabled／needs-review contract處理。保存的是使用者決定與人工輸入，不保存stale virtual closure；automatic fact與Review提示仍由目前DXF重新計算。

**Alternatives considered**

- 以新自動結果取代人工正式化，並把舊人工決定標記`requires_review`：未採用；使用者已明確選擇保留人工決定。
- 完全隱藏自動辨識已成功：拒絕；使用者需要知道人工結果現在有可替代的automatic evidence，才能日後主動重新採用自動結果。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 Architecture 本身**。

| Layer／模組 | 責任 | Dependency direction |
| --- | --- | --- |
| `dxf_import/waler_topology_recovery.py` | pure source-scope topology hypotheses與typed closure provenance | → `geometry.py`、`models.GeometryTolerances` |
| `dxf_import/waler_contact_face.py` | envelope authority orchestration、轉成`WalerEnvelopeFacts`、既有contact finalization | → recovery pure service、geometry／models |
| `dxf_import/recognition.py` | 將fact投影到candidate與diagnostics | → contact-face facts；不依賴Review／UI |
| `dxf_import/importer.py` | 保持現行reader、grouping與pipeline orchestration | → recognition；不新增跨層state owner |
| Review／Presentation | 顯示existing message／recognition method projection | → Workflow snapshot；不重算gap |

Recognition core不依賴Dialog、Preview或Review Workflow；Domain／Algorithms／Application不新增對DXF細部provenance的依賴。若新增module，維持package internal API，不從`dxf_import.__init__`公開。

## Backward Compatibility／Persistence

- `GeometryTolerances`新增有default的尾端欄位，既有具名建構保持相容；若有位置參數測試，需確認不受欄位順序影響。
- `WalerEnvelopeFacts.virtual_closures`使用空tuple default，既有精確contour、HATCH、MLINE與test builders保持相容。
- 新的`recognition_method = "waler_source_topology_recovery"`只出現在本次新成功路徑；既有method值不改名。
- 已保存的`manual_overrides`與`waler_engineering_line_formalized`欄位保持原schema；實作只調整same-fingerprint replay對fresh `formal/automatic` Waler的precedence，並以既有Review projection顯示非阻擋提示。
- 不新增Project JSON schema、migration或Solver input欄位。DXF Review若序列化method／messages，沿用現有寬鬆字串contract與fingerprint safety。
- Rollback是停用新authority path或把具名gap設回不適用；原始DXF與Project資料不需要資料遷移或回寫。

## Risks / Trade-offs

- **[Risk] 既有LINE grouping使用`50 mm endpoint_tolerance_mm`，可能先把多個鄰近component放入同一group** → Recovery不得再擴張group；whole-source uniqueness、branch與competing-envelope檢查必須阻擋誤合併，並以合成反例測試。
- **[Risk] complex INSERT detail可能產生大量rail pairs，造成組合增長** → 先套既有direction／length／overlap／width gates；只對合格rail pairs做兩端connector path，並用canonical geometry去重。若實測仍有性能問題，只能做不改變winner語意的索引優化。
- **[Risk] recovered source可建立envelope但下游沒有唯一support side** → 保留既有`WALER_CONTACT_FACE_UNRESOLVED／AMBIGUOUS`；不把envelope成功誤報為可匯入。
- **[Risk] info message與typed fact漂移** → 只由`WalerEnvelopeFacts.virtual_closures`格式化訊息，不在Presentation重新量測。
- **[Risk] `5.0 mm`可能讓允許集合以外的既有來源改變** → Decision 7的四圖面全來源characterization是hard gate；W4、W6已經characterization並由使用者接受，任何W3／W4／W6／W7以外差異都停止並回報，不能只靠focused cases宣稱安全。
- **[Trade-off] `5.0 mm`不會修復較大drafting gap** → 這是明確界線；超界來源仍進Review／人工工具。如正式fixture證明界線不足，先修改Spec而不是調大共用tolerance。
- **[Trade-off] 本change不處理缺失整條端板或任意BIM碎片重建** → 避免以猜測補造實體；未來需以獨立change定義更強的Waler whole-root evidence。

## Migration Plan

1. 先加入pure recovery types／service與focused tests，不接上production pipeline。
2. 在未接production extractor的狀態下，完成四份fixture的全Waler source before／after characterization；W4、W6的額外變更經使用者接受後，若W3／W4／W6／W7以外有任何改變，停止並回報。
3. 只有characterization gate通過後，才將service接入`extract_waler_envelope_facts()` authority order，確認既有exact／HATCH／MLINE／INSERT fallback tests不變。
4. 投影candidate method與Review info provenance，並依Decision 8讓有效`manual_repair`在same-fingerprint replay保持優先、顯示自動辨識提示。
5. 驗證source exclusion／restore、warm／cold Resume、fingerprint lifecycle與Y29第一層W3／W4／W6／W7 production regression，再跑Y1A、Y05、`Y29_test.dxf`相關回歸。
6. 若需回退，移除extractor中的recovery tier與新提示即可；typed default欄位及既有manual override資料可保留而不影響舊outcome，無資料遷移。

