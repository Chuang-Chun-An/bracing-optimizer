# 圍令圖塊重複幾何分流設計

## 閱讀導航

| 優先序 | 現在要讀 | 可以先跳過 |
| --- | --- | --- |
| P0 現在必讀 1 | 方案摘要、D2 完整包含與有限線段等價 | 其他構件的辨識路徑 |
| P0 現在必讀 2 | D3 保護優先序與高程不參與資格 | Solver、材料配置與 GUI 編輯細節 |
| P1 實作前閱讀 | 「來源分類與既有工程流程的責任邊界」、D1 一次辨識、D4 診斷、D5 排除／保存、D6 驗證；[tasks.md](tasks.md) | 不相關的舊 change |
| P2 需要時再讀 | 背景、Architecture Alignment、風險與取捨；遇到獨立資料恢復問題時查來源身分／Review 保存契約 | 不要求通讀整個 repository |

## 方案摘要

採 A：**完整包含只是必要條件；還須與圖塊自身實際有限邊界等價才可略過**。先保護既有 independent／manual／persisted facts，再判斷相同合法用途、可靠 envelope、containment、geometry equivalence。高程、材料及 contact face 完全不參與本能力的 eligibility。

「來源事實」是原 DXF root 第一輪自身幾何；「有限區域」是其外緣與端部界線圍成的區域；「等價線段」是與實際已確認 finite boundary／envelope segment 的端點及雙向覆蓋一致的線；「保護快照」只投影既有獨立資料存在事實及來源引用，不另存正式設定。

```text
獨立頂層 LINE
  → 有既有獨立／人工／保存資料？
      YES → PROTECTED；保留，原 validation 繼續
      NO
  → 相同合法 Waler source usage／group？否 → 保留
  → root 第一輪自身 finite envelope 唯一可靠？否 → 保留
  → LINE 整條在實際有限區域內／邊界？否 → 保留
  → 與實際已確認有限 boundary／envelope segment 等價？否 → 保留
  → AUTO_SUPPRESS；保留 DXF／source／debug，不建獨立候選，不回流
未略過 LINE → 既有 loose-line recognition（人工排除仍沿原語意）
圖塊 → 重用首次來源結果，繼續原正式工程 gates
```

此決策不讀高程／材料／接觸面，也不以 root active／excluded 決定來源幾何是否存在。5／25／50 mm 不得擴張包含或等價。

## 決策對照

| 決策 | [新規格](specs/dxf-waler-block-line-suppression/spec.md) Requirement | 任務群組 |
| --- | --- | --- |
| D1 單次來源辨識與不可變結果 | 圖塊必須先以自身來源完成一次辨識 | 1、2 |
| D2 containment + 實際有限 segment equivalence | 散線必須整條位於實際有限範圍內；散線還必須與圖塊實際有限邊界等價 | 1、2 |
| D3 保護優先且不使用高程資格 | 只有相同圍令用途的原始頂層 LINE 才適用；已有獨立資料的來源必須保留；[組別 delta](specs/dxf-waler-level-groups/spec.md) | 2、3 |
| D4 分流與完整追溯 | 略過只改散線分流且不可回流；略過須可追溯但不新增人工排除操作 | 2 |
| D5 原始事實不因排除消失 | 分流須可穩定重建且不改保存格式 | 3 |
| D6 幾何等價及防擴張驗收 | Y05 第三層須驗證正確分流而非保證全圖成功；其餘邊界情境 | 1、4 |

## 背景與現況

動機見 [proposal.md 的 Why](proposal.md#why)。相關實作觀察：

- `DXFImporter.convert` 依 role／layer 準備來源，`_geometry_groups` 分離 root INSERT 與頂層 LINE；`_merge_related_line_groups` 早於候選建立。
- `_candidate_from_group` 與 `_characterize_waler_candidate_envelope` 已建立來源外緣；圖塊 fallback 與一般散線辨識不同，本案保留。
- `WalerEnvelopeFacts` 的 `component_key`、`source_handles`、`outer_faces`、`evidence_segments` 與 `virtual_closures` 可區分實際來源支持及虛擬補足。source geometry 與正式 contact face 是分階段事實。
- HATCH claim、來源排除、catalogue 與 Review 保護皆可能早於一般候選建立，不能等最後去重或 UI 才刪候選。
- Workflow 現有高程投影的 active 篩選不足以代表所有既有獨立資料；無高程舊構件、失配／待確認紀錄及人工決策亦需保護。這只需要來源引用／存在事實，不需要讀高程值或使用高程 compatibility。
- 唯讀檢視第三層 DXF 原座標可見：DAF 長邊約 x=-55914、y=-9800～9800；三條指定 LINE 的有限端點與該邊只差浮點尾差，另兩條位於 x≈-55886。這是規劃依據，不是已實作測試結果。

以下均為待實作設計。本輪只修 planning，不跑 production tests 或 implementation verification。

## 設計目標與非目標

把來源重複表示分類限制在 DXF 來源準備與純幾何層，保護既有設定，保持一次 root 辨識、既有 staged adoption 及保存契約。跨 layer 索引只服務同用途的本項幾何比較，不放寬一般來源合併。

不建立 block ownership、附屬來源或高程資格服務，不以內部位置推論重複，不讓材料／支撐／接觸面／人工線回饋原始 envelope。完整 scope 見 proposal。

## 來源分類與既有工程流程的責任邊界

本案只新增 A：未受保護 raw top-level LINE 是否重複表達某 root INSERT 第一輪已確認的實際有限來源邊界。此 source-destructive exception 僅依 protection、source usage／group、可靠 finite envelope、containment 與 geometry equivalence；完全不讀 elevation value/status，不將既有 elevation record 的有效性用作保護條件。

B 是已獨立 source／member 的既有工程責任。依下列目前正式主規格保留，不在本案另寫 elevation-aware pipeline：

| 既有責任 | 正式 Requirement |
| --- | --- |
| 來源整合及獨立身分保護 | `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」 |
| 正式連接與候選／方向證據 | 同 capability「同高程是必要條件而非連接保證」、「候選與方向證據只能使用同高程構件」 |
| HATCH claim | `dxf-rc-waler-hatch-recognition`「HATCH 與等價外框 LINE 不得產生重複辨識」 |
| overlap／competition diagnostics | `dxf-waler-overlap-diagnostics`「重大共線重疊必須產生來源診斷」、「競爭關係必須升級為 blocking error」 |

不新增／移除 B 的 elevation gate、不重定義 eligibility、不重排 elevation／geometry validation，也不改 missing／collision／requires_review 處置。一般 LINE／outline／rail consolidation、candidate dedup、Strut／Brace finalization 等仍由原正式流程負責。這些引用不是本案新增實作項目或新增工程驗收；受影響的原有測試只作回歸，不能藉此擴大 scope。

## 設計決策

### D1：先準備 root 自身幾何，重用一次來源結果

在一般散線合併前，準備全部圍令用途／CAD layer 的原始 root 來源結果及有限邊界，建立本次 convert 的唯讀索引。保留被排除 root 的原始來源證據，讓它在正式候選篩除前仍可證明重複表示；不為此恢復 active model。本能力的 raw-source 重複幾何判斷不得以高程 reading、material match 或 contact-face formal 狀態作前置條件；這不要求改動既有獨立構件工程流程的 gates 或 validation 順序。

每 root 依原演算法辨識一次，保存來源候選或失敗結果、原訊息、原排序位置及不可變幾何 facts。正式路徑重用，不再分析一次。將幾何從下游可能變動的 candidate 複製為本輪不可變值；失敗與成功訊息只提交一次，原候選排序保持。

HATCH 自身及其既有 claim 路徑不改；已由其原規則處理的 evidence 不改標為新的人工或圖塊排除。新操作只處理本 capability 的頂層 LINE，不吸收其他型別／root，不改既有 layer／root consolidation。

拒絕先建立所有散線候選再刪除，因為已產生複合來源／catalogue；也拒絕第二次 root 辨識。準備全部同用途 layers 可避免先遇 LINE、後遇 block 的迭代順序影響分流。

### D2：完整包含後，再證明實際有限線段等價

在 DXF 純幾何層增加兩個獨立 predicate，供同一來源分流使用：

1. **containment**：由首次可靠外緣及有限端部形成實際區域，驗證有限、非退化、無自交及唯一性；檢查整條 LINE，包括邊界。AABB 僅可快速排除，非最終判定；非矩形需確認各子區間，不能只查兩端。無法可靠建區域時保留。
2. **geometry equivalence**：與同 root 第一輪實際已確認且有完整來源支持的每條 finite boundary／envelope segment 作等價比較。固定 `epsilon = NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6 mm`；對 segment AB 與 CD，正向或反向端點配對的最大歐氏距離須 <= epsilon，且雙向有限線段覆蓋的偏差均 <= epsilon。等號接受；任一條件超過則不等價。這是對已確認線段的比較，不是挑最近線或排序 winner。

只有兩項都 true 才可繼續略過；protection、型別與用途條件仍須先通過。僅位於 polygon 內、單向覆蓋、邊界真子段、延伸線、內部平行線與斜穿線不等價。不得臨時拼接多條邊湊成匹配；可重用第一輪已確認的正規化 segment，但必須保有完整實際來源支持。

開放平行長邊為包含測試連接有限端點所成的端部界線，只是區域界限；若沒有實際來源 segment，不能用作 equivalence 證據。既有 `virtual_closures`／topology 補線亦不能冒充實際匹配邊。第一輪原演算法可照舊產生 envelope，本案不將其 5 mm recovery、25 mm collinearity 或 50 mm grouping 引入等價判定。

所有誤差以 mm 距離尺度計算，局部平移降低大 WCS 消去誤差，不以未正規化叉積直接比較距離精度。不按世界座標大小放大 epsilon，不用材料寬度、名稱／ID、人工線或正式 contact face 補幾何。boundary 可有多條合法匹配，不挑接觸側才略過。

拒絕 containment-only block ownership、AABB 代替本體、只看端點的 containment，以及 5／25／50 mm「靠近就略過」。內部不重合線明確保留，是 A 方案的防擴張條件。

### D3：獨立資料保護永遠優先，與高程資格分開

優先序固定：**existing independent／manual／persisted source facts > automatic block geometry suppression > ordinary loose-line recognition**。

Workflow 在自動分流前恢復／投影所有既有來源事實：independent member identity、source binding、elevation record（任何值／狀態）、manual engineering line、manual material override、confirmation、exclusion、saved independent source record、composite membership 及其他正式 identity facts。高程資料只讀取來源引用及「紀錄存在」，不讀其值／有效狀態來決定略過或保護。

保護不是成功驗證後才獲得的權利。invalid／mismatched／colliding／requires_review 資料也保護對應來源，同時保留原 validation；不能先清掉問題紀錄再略過 LINE。若引用無法安全還原，沿原驗證拒絕／待確認，不把無法建保護集合解讀為空集合。

以既有完整 normalized source identity 投影全部 constituent handles；任一命中即保護完整複合來源，不拆五線集合的三條，也不以 W*／幾何接近／位置猜配設定。預覽與本案 debug 不算獨立構件設定。

保護快照是 Workflow 傳入 importer 的內部唯讀來源事實投影，可重用既有來源識別／集合工具；不得透過 `ElevationContext.reading`、`compatible` 或高程狀態過濾來決定資格。必要的內部投影只含來源引用及保護事實，Recognition 不回讀 Workflow／JSON／UI。

對完全無保護的頂層 LINE，依序查相同合法 source usage／group、可靠 envelope、containment、equivalence。同用途可跨 CAD layer，比較不得跨 `waler`／`waler_secondary`。多 root 皆成功匹配時只略過一次，保留所有 root／segment matches；只有 containment 的 root 不算成功匹配，不合併 roots、不選 owner。

拒絕只保護 active／有效高程、把無效資料當缺席，以及將缺高程補零。移除 suppression elevation gate 不改原工程 compatibility／validation，也不建立或啟用任何高程 subject。

### D4：在 LINE 合併前略過，保留完整幾何追溯

在 `_merge_related_line_groups`、source catalogue、candidate／ReviewItem 建立之前過濾成功匹配 LINE；未略過線照舊，已有人工作用者沿原決策。保留 `SourceGeometry` 與 DXF bytes，不把 LINE 加入 block handles，不建獨立 W*／高程 subject／owner／人工 exclusion。

沿用 `EntityDebugInfo` 或既有 evidence 投影，給成功略過來源功能等價於 `AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY` 的清楚原因。每筆至少可還原：

| 追溯內容 | 本次意義 |
| --- | --- |
| LINE handle、layer、source usage | 被略過原始來源 |
| matched root handle | 真正通過全部幾何條件的 root |
| matched boundary／source fact identity | frozen source facts 內的實際有限線段引用 |
| containment outcome、equivalence outcome | 兩者皆成立，不只記「在範圍內」 |
| root_excluded | 該匹配 root 當前人工排除狀態 |
| suppression reason | source boundary 的重複幾何表示 |

線段引用可由 root 完整 identity、既有 `component_key` 及不可變實際 segment reference 決定；有原子來源 handle 時一併保留。不得用 W* 作永久識別，不需為此新增保存欄位。多 root 狀態各自記錄。

可沿用非阻擋 `boundary_evidence` 但須與 HATCH 原因區分；不新增 blocking ProblemRecord 或人工 restore。raw entity counts 仍是檔案事實，candidate／member counts 才反映略過。Presentation／summary 共用結果，不另寫判斷。

root 下游高程／材料／接觸側失敗不觸發散線回流，亦不因此啟用 excluded root。原失敗診斷仍保留。拒絕只隱藏 UI 錯誤或把自動分類塞入 `excluded_sources`。

### D5：排除只影響正式效果，原始幾何可穩定重建

唯一來源幾何 truth 是通過原 fingerprint 安全流程的 DXF／首次不可變來源 facts；既有獨立／人工資料由 Workflow 持有，人工排除 truth 仍是既有 `excluded_sources`。範圍、匹配及略過結果皆為本輪派生資料，不新增 owner、附屬來源或保存版本。

excluded root 只要原 source 存在、source usage／group 適用、自身第一輪有限 envelope 可靠，即可提供幾何證據。LINE 仍須先通過 protection、完整包含及實際 segment equivalence。判斷不讀任何 root／LINE 高程值或狀態，不新增排除圖塊的高程資格分支，也不啟用既有非 active 高程紀錄。

active → excluded → restored 在相同來源／用途／保護事實下保持同一重複 LINE 集合。被排除 root 不產生正式 member／material、connection 或 contact-face 工程效果；診斷只呈現 root_excluded，不使來源事實消失。原幾何不可靠時不使用舊範圍／排除紀錄補證據。

正式人工線／材料／接觸面不改原始範圍或可匹配 segments。DXF、用途或保護事實實際改變時重判；cache 只可重用相同有效幾何／保護輸入，必要時補派生 cache 的失效條件，不增加高程 eligibility。

保護必須先於破壞性分流與 replay，不是先略過後才試著恢復資料。略過線未建立獨立 member／高程紀錄，保存重開不因只有 debug 被誤保護或因沒有紀錄而復活。舊獨立資料仍全部保護；completed Project Open／Save 不重開 DXF 辨識。

沿用 `_recognize_staged` 的複本計算及成功後採用，失敗保留原 state。拒絕永久保存略過 handles、排除就取消來源證據及另建高程資格服務；它們會造成漂移或違反本能力純來源幾何語意。

### D6：以等價證據、反例與生命週期驗收

後續 apply 的驗證分三層：純 containment／equivalence、importer 一次辨識與分流、Workflow 保護／排除／保存。依 spec 逐項驗收，不以暫存容器形狀或全圖成功作替代。

DAF 局部要逐條證明 `D8D／DA3／DA8` 的 containment 與 equivalence 都 true，且指向同一實際有限來源邊界；比對該邊兩端及雙向覆蓋，不僅判 x 在範圍內。DAF 自身 identity、axis、end facts、約 358 mm 寬度不變。`D8E／DA9` 外側約 28 mm，保留原流程及原失敗，不擴成約 386 mm，不以 W* 作固定識別。

必備 anti-overreach fixture：完整在 DAF／synthetic region 內的斜線、另一位置的平行線皆不等價，必須保留 loose-line recognition。純函式還覆蓋完全重合、反向端點、<=1e-6 尾差、>1e-6 offset、短子段、部分延伸、另一實際邊界、虛擬端部拒絕、旋轉及大 WCS。

保護情境涵蓋有效與無效／失配／碰撞／待確認資料、複合來源及各種人工決策；獨立高程紀錄只以存在保護。改 root 高程或正式 material／contact face 不改幾何略過資格。active／excluded／restore、幾何不可靠 excluded root、無 cache 磁碟續作及診斷完整性分別驗證。

用窄 instrumentation 確認每 root 來源辨識一次、messages 不重複；不禁止原下游的必要 finalization。四份其他素材及受影響 HATCH／level group／來源保存等既有測試只作回歸保護；不能把它們轉為本案新增高程 filter、same-elevation-first 流程、blocker 或 Strut／Brace 配對政策的實作／驗收。預期減少的只能是本規格允許的無保護重複 LINE，不無條件更新基準或降低 assertion。

其中改 root 高程的測試只證明 A 的 suppression eligibility 與高程無關；有 LINE 紀錄的測試只證明 protection。它們不重新驗收或定義 B 的高程比較、consolidation、duplicate／overlap／competition 或連接規則。以上均為未來實作任務，本輪不修改／執行 tests。

## Architecture Alignment

沿用既有 Architecture；只增加一項明定的原始重複 LINE 分流例外，不改 layer 或依賴方向。

| 責任 | 放置位置 | 單一資料來源／投影 |
| --- | --- | --- |
| 獨立資料保護、保存恢復、staged adoption | `review_workflow.py` 與既有來源工具 | 目前／保存來源事實 → 唯讀保護投影，無效資料亦保護 |
| 一次 root 準備、匹配分流、debug | `importer.py` | 原始 groups／frozen source facts；不查高程資格 |
| 有限區域與實際有限 segment 等價 | DXF 內部純幾何 helper | 來源支持的 facts／precision → containment 與 equivalence |
| 顯示／摘要 | 既有 Presentation／snapshot 消費端 | 只讀同一結果，不另算等價或改人工排除 |

依賴仍為 `Presentation → DXFReviewWorkflow → Recognition／pure operations → models／geometry`。Domain／Algorithms 不參與；Recognition 不 import Workflow／Tkinter，不新增通用 ownership abstraction。未來實作驗證後才更新 Architecture／Workflow 的來源例外與流程，本輪不改長期文件或 Domain／Solver。

## 風險與取捨

- **只做包含而吞掉內部其他線** → equivalence 獨立必要條件，內部斜線／平行線反例必須保留。
- **以虛擬補線或容差拼成等價** → 只對實際來源支持的有限 segment，用 1e-6 mm 及雙向覆蓋，不新增邊界。
- **無效來源資料被濾掉後失去保護** → 存在即保護，無法安全解析沿原驗證拒絕／待確認，不當空集合。
- **把高程 engineering gate 誤帶入來源分類** → protection 只取紀錄存在及來源引用；eligibility 不讀值／狀態；高程工程驗證照舊。
- **排除 root 讓重複線換身分復活** → 用可重建原始幾何匹配，診斷標 excluded；正式效果維持停用。
- **第三層結果被誤報為全圖成功** → 分別交付三／二分流證據與剩餘 blockers，不降低 assertion。

## 相容性、導入與待決事項

無新 dependency、schema migration、Project rows 或 DXF 修改。後續先做純 predicate、來源保護及 importer 分流，再完成 Review／素材／boundary 回歸；長期文件與 implementation verification 留在未來 apply 的末段。舊獨立來源仍保護，因此不在開啟舊 Review 時自動清理舊構件。

目前沒有 Blocking／待決工程問題。若必須放寬有限段等價或消除已有獨立資料，先修訂 proposal／spec，不以實作方便改規則。若未來回復此功能，可撤回派生分流與保護投影；沒有新持久化 owner／schema，無需逆遷移。
