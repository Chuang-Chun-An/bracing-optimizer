# 初始設定與圍令判側技術設計

## 閱讀導航

- **P1 補充範圍**：同來源角撐的確認衝突只需讀 D7；不影響 D1～D6 已接受決策。

| 優先序 | 現在要理解什麼 | 對應段落 |
| --- | --- | --- |
| P0 現在必讀 | 初始值如何解除辨識循環且不變成永久 fallback | D1、D2 |
| P0 現在必讀 | 跨高程如何只影響選側 | D3 |
| P1 實作前閱讀 | 自動分組、型式與正式交接 | D4、D5 |
| P1 實作前閱讀 | 人工修改、續作與 cache 不漂移 | D6；「相容性與導入」 |
| P2 需要時再讀 | 模組責任與取捨 | Architecture Alignment、風險表；Solver 算法與輸出排版可先跳過 |

先看 [proposal.md](proposal.md) 的現況與目標；精確可觀察行為以本 change 的七份 delta specs 為準。

## 方案摘要

在 Review 的私有候選裡，先給確定新來源一份有界的 0／100 mm 初始輸入，完成幾何辨識與判側，再把可靠來源寫成一般 `MemberDesignSettings`，重投影並驗證後一次發布。初始來源值是這次交易的準備輸入，不是發布後的第二份高程來源。

圍令判側另外查詢不分高程的合格平面 relation；正式 terminal topology 保持原同高程集合。兩種權限使用同一組來源幾何工具、最後只產生一份 Waler contact outcome，不複製工程算法到 UI。

## 決策對照

| Decision | 選擇與理由 | 拒絕的替代方案 | 規格／任務 |
| --- | --- | --- | --- |
| D1 | 明確新來源集合才有 bootstrap 初值 | 所有缺值一律讀 0，會抹掉舊缺值／來源失配 | 初始設定「新來源」「不得覆蓋」；tasks 1、2 |
| D2 | 一次 staged 初始化、發布正常設定 | 完成匯入時才分區，無法解除前段辨識循環 | 初始設定「原子且可重現」；tasks 2、5 |
| D3 | 平面 side evidence 與同高程正式 topology 分流 | 移除全域 `compatible()` 高程 gate，會建立跨高程連接 | 高程連接與接觸面 deltas；tasks 3 |
| D4 | 可靠正式 topology → 既有全組方向與唯一排序 → 不確定者自行成區 | 未定義的空間段、距離 clustering、貪婪選群與舊 5 mm 等長限制 | support-adjacency delta；tasks 4 |
| D5 | 普通分區、空材料型式、來源圖面資訊獨立保留 | 偷選 H350、HATCH 強制寫 RC，或新增匯入豁免 | 型式與圍令分組 deltas；tasks 2、5 |
| D6 | exact source identity＋既有 lifecycle 保護，cache 明確納入新政策 | 每次 refresh 重分區、按 W／S 顯示碼搬設定、引入新 schema | 初始設定生命周期；tasks 5、6 |

## 現況與限制

- `DXFReviewWorkflow._recognize_world_result()` 在 v2 使用 `fresh=False`；`ElevationContext.reading()` 無有效記錄即缺值。
- Importer 的 contextual Strut 路徑在建立 `waler_context` 時經 `compatible('strut', ..., 'waler', ...)` 篩選；Y1A 的 Strut 因缺高程而失去有限 span。只讓設定視窗接受錯誤，救不回尚未進正式 collection 的 Strut。
- `_resolve_waler_contact_geometry()` 目前用同一份 `build_member_terminal_evidence()` outcome 同時填 Strut terminal topology、選 Waler 接觸面與建立 Brace verdict。單純取消其高程 predicate 會污染正式關係。
- `MemberDesignSettings` 已包含 forms、zones、typed assignments 與 beam_settings，可保存本次初始資料。`review_design_materials()` 會以設計材料投影 Waler／Strut；來源判讀須在投影前保留。
- 歷史 commit `32ad37a` 的 `dxf_import/initial_zoning.py` 曾在完成 Review 後建立分區；現行已移除，`tests/test_dxf_initial_zoning.py` 明確要求留白。舊算法只有結構參考價值，不能整份復活。
- 此前隔離診斷：舊模式 Y1A 為 4 Waler／15 Strut；新 v2 初次為 4 provisional Waler／0 Strut；僅補 Waler／Brace 高程可恢復四支接觸面，但 Strut 仍為 0。這是觀察到的現況，不代表本設計已驗證。

## 目標與非目標

目標是集中初始化、保持一般設定單一 authority、使自動資料與人工資料走相同檢核。初始化期間可分成幾個純計算步驟，但對外只有一次 Review mutation，不新增可見的「等待預設確認」階段。

不恢復舊資料缺值、不建立跨高程正式工程關係、不把未知來源當新來源、不更改 Solver 搜尋或使用者已接受分區。Main／CAD 自動歸區不在這次實作範圍。

## Decisions

### D1：只為明確新來源建立有界的初始高程 context

新增小型、純資料的初始化規劃服務於 `dxf_import/`（例如 `initial_design_settings.py`）；輸入為 immutable 來源／用途分類、目前設定、已接受來源身分、source protection 與保留名稱，輸出私有初始計畫。UI 不計算預設政策。

在 recognizer 需要高程前，依明確用途對新來源準備 `0` 或 `100`；`waler_secondary` 是目前 layer role token，不以檔名、DXF Z、名稱中 L2 或材料推測。初始 context 的可用範圍限於此次確定的新 root／完整來源組，整合後仍須原 exact-scope／來源資格，不從預設數字擴大 merge 範圍。

`ElevationContext` 可以承接這份 immutable 初始化輸入，但既有 records、source bindings、unavailable subjects、recovery flags 優先；不得將 `fresh=True` 或 `reading(None)=0` 當 v2 全域策略，因為這既無法區別第二層，也會掩蓋刻意缺值。

新來源判斷依初次 session 邊界與既有來源 catalogue／`elevation_independent_subjects`／完整 subject identity。saved paused Review 的 assignment 空白不代表新來源。changed-content recovery 先完成其原映射流程，不以未匹配來源套初值。分割／雙圍令子構件用既有 subject 與 parent lineage 判斷，不靠 handles 包含或 W* 名稱猜測。

拒絕把初始化記錄當新持久化設定格式；成功後正式值只有分區／托梁設定。對新來源的判斷與 receipt 必須能由既有保存的已接受來源集合重建；若實作發現現有契約不足以保護明確清空，應停止回報設計衝突，不能自行補一個 wire-format 欄位。

### D2：在私有 Review 候選完成初始化並以一般投影發布

沿用 `recognize_staged()`／`_adopt_prepared()` 與目前 revision／fingerprint 守衛：

1. 凍結既有來源與設定 baseline，準備 D1 的新來源初始 context。
2. 依既有 stage order 辨識幾何，完成 D3 接觸面與正式關係。
3. 對可靠的新增正式構件執行 D4 分區及 D5 型式／高程建構，綁定 exact source subjects。
4. 用正常 `review_design_elevations()`／`review_design_materials()` 投影，執行原派生重建及人工重播。重建使用已準備的設定，不再當作全新初始化。
5. 重驗 baseline、引用與幾何，成功才發布完整 result／settings／elevations／confirmation／cache revision。

若因派生後才出現可靠 CornerBrace 等輔助 subject，可在同一私有候選以新增 subject 差集完成有界的單調補齊，再重建其直接相依；每個 exact subject 只處理一次，無新 subject 即停止，不做無限制 retry。正式 collection 仍須 recognizer 自己證明，不能從 failed debug 憑空造構件。

發布前初始 context 的值必須與設定解析結果相同；若不同則整筆失敗。發布後不保留另一個「預設讀值」分支。`completion_status()` 不新增特殊放行，讀到正常有效設定就走原 gate。

### D3：讓平面判側查詢與正式 terminal topology 有不同權限

在 `recognition._resolve_waler_contact_geometry()` 清楚分開兩份只讀輸入／outcome：

| 用途 | 高程資格 | 可以發布的效果 |
| --- | --- | --- |
| 正式 terminal topology | 有效且相同 mm | Strut selected terminal、Brace verdict、正式連接及其衍生效果 |
| Waler 平面判側 | 不以高程篩選；其餘來源、有限幾何、方向資格不變 | 該 Waler 的側向證據與選定自身實體外緣 |

重用 `waler_contact_face.py` 的有限 relation／body-vector／unique-first 純操作，將 formal selected identity 和 planar query target 的權限在 typed port 分開。平面查詢使用來源支持的 immutable 軸線，不以已投影端點重猜；對另一目標 Waler 評估平面 relation 時，不清除或覆寫原已定正式 identity。不得直接拿跨高程 relation 寫入 `candidate.waler_terminal_topology` 或傳給 `build_brace_terminal_verdicts()`。

平面 outcome 可追溯來源及用途，但其 unique／competing 只表示該幾何查詢的 evidence authority，不能被誤解為正式同高程 terminal 已唯一。與同高程正式查詢共用幾何 helper，不共享可被 downstream 當正式 connection 使用的未標權限容器。

原 unique-first precedence 不改：可靠 unique 側向優先；原本可用的 competing evidence 仍有限可用；退化、缺證據或 authoritative 兩側衝突維持 blocking。不同高程不另加優先順位或多數票。所有來源路徑用同一規則，第二層不是特殊分支。

`resolve_waler_contact_faces()` 只產生一份 Waler canonical contact outcome。後續 endpoint adjustment、候選採用、forbidden point 與 Beam／CornerBrace association 僅接受同高程 formal topology。雙圍令的既有 paired-axis／paired-face 權限仍須原 pair context，不能因新增平面證據複製另一支 connection。人工正式化的 exact-source 優先權不變。

### D4：可靠正式 topology 優先，幾何歸屬不唯一即自行成區

#### 可重用的 facts 與其界線

`domain/support_adjacency.py` 已有有限 axis／中點、canonical undirected direction、全組任兩 physical axes 的 5° 資格、common／row direction，以及 unit 代表位置的橫向投影與 1 mm tie。`validate_support_axes()` 驗證的是呼叫者給定的集合；即使有 issues 仍可能回傳 common direction，因此必須先檢查 `is_valid`。`project_support_units()` 在 tie 時也會回傳一份陣列，該陣列不得當成已通過的排序。

physical unit 建構語意在 Application builder：普通支撐各一 unit，既有正式 shared lanes 先收為一 unit，代表位置為 lane 中點平均；Domain 不自行認可 pair。重用純 facts 與此 unit 語意，不直接呼叫需要既有 Zoning／設計準備資料的整個 Solver builder。

目前沒有可直接重用的「連續幾何段」、自動 membership 或 Waler-chain identity contract。新增的只是本 change 的保守初始化政策，不把排序唯一宣稱為「工程上同排」，不發明距離式空間分群服務。歷史 initial_zoning 僅供閱讀，不恢復舊等長、run 選擇或警告規則。

#### 第一級：可靠正式 topology

輸入 topology 必須附有正式同高程與有限幾何資格；非空 `FromWaler`／`ToWaler` 字串不足以單獨證明可靠。兩端同一 pair 的比較不受 From／To 反向影響，但必須解析為目前正式 subjects，而非把顯示 W* 當永久身分。

相同兩個正式 Waler subjects 可直接表示相同 pair。不同 Waler subjects 是否屬同一 chain，只有存在可驗證的正式 chain mapping 才採等價；現行 `support_adjacency` 沒有這個 mapping。沒有可靠 mapping 就標示 topology 不足，不以鄰近、共線外觀或歷史顯示碼補造 chain。

可靠不同 pairs 是明確拆分依據。可靠相同 pair 的 units 仍須通過全組 5° 與唯一橫向排序才可同區；topology 不取代原幾何資格。D3 的 planar side-only、跨高程 relation、未解 terminal candidates、nearest Waler、contact-face outcome 與來源順序皆不得輸入此 port。

#### 第二級：只用既有資格形成無競爭的初始建議

Topology 不足的 unit 只考慮以現有全 physical-pair 方向資格成立的候選集合；以完整集合計算 common／row direction，再投影 units。整個集合全組 <=5°、投影無 <=1 mm tie，且無互斥候選歸屬時，才可作同一初始區。無 topology 的四支同向、排序唯一的支撐可以同區；即使其中兩支距離非常遠，結果也不能僅因「遠」而改變。

候選範圍不得由距離、長度、重疊、密度、bbox、pitch 或 nearest cluster 產生。可用既有「units 間方向相容」關係找待檢查範圍，但關係的傳遞閉包只表示可能存在競爭，不表示整個範圍可合併；必須重新驗完整集合。這是規劃服務中的保守集合處理，不是增加 Domain 的 grouping authority。

若有可靠 topology 的初始候選區，未知 unit 只有在現有資格能唯一支持其歸屬、且不跨越不同可靠 pairs 時才可加入。可同時歸入兩個互斥候選區者自行成區；不得用投影較近、端點較近或多數票選一區。候選與競爭必須基於同一份凍結輸入判斷，不依先處理哪個區改變答案。

#### 第三級：仍不唯一時採 false-negative

方向鏈 0°／4°／8° 雖兩兩相鄰可相容，但全組不合格；若沒有其他可靠 facts 排除 `{0,4}` 與 `{4,8}` 的競爭，三個 units 各自成區。不為減少區數搜尋最佳分割或用 ID／列舉順序挑一組。

1 mm tie 或其他互斥歸屬範圍中的 units 自行成區；其餘候選必須重新以完整集合驗證，無法唯一成立則繼續保守拆為單 units，不依相容邊的 first-fit 拼群。至少可把整個未能證明唯一的候選範圍分為單 units，不要求最大合併率。

正式接受 shared pair 是不可拆 unit，遇到上述 fallback 也保留兩 lane 同區。未正式接受／pending pair 不提升，可辨識的兩支普通 Struts 各自參與；不能為分區修復非法 group 或消除原問題。只決定 membership，不改 partner／origin／ordered layout、Strut From／To、Jack／Shim／RequiredJoints 或 shared 內部工程資格。

所有層級都不傳普通支撐 length tolerance，不要求縱向重疊，不設最大距離、gap factor 或任何額外 proximity threshold。1 mm 只作 ordering ambiguity，不能拿來當 duplicate detection 或 membership 距離門檻。原數值精度政策不變。

#### Y1A 的最小需求與取捨

唯讀白箱 probe 與既有 `tests/test_initial_single_support_y1a.py` 顯示，S1～S15 全部有正式 W3→W2 pair，canonical direction 為 `(0,1)`；row direction `(-1,0)`、排序 S15…S1、無 projection tie，最小相鄰投影差 5000 mm。因此 Y1A 初始支撐可直接成一區，不依賴 topology-missing fallback，也不需為此加入 spatial heuristic。

這份查證不是尚未實作的新 v2 驗收。新的正式測試仍須從 bootstrap 開始證明 4 Waler／15 Strut 與相同 membership。初始化傾向多一些可編輯 zones，而非猜測合併；不新增預設警告、不隱藏原 blocking，真正求解仍由原 group direction、同向、排序與 Jack 規則把關。

### D5：用正常型式承載空材料，保留圖面資訊

為實際存在的五種 roles 各建一筆空 `material_spec` 的 `MemberForm`；同 role 的支撐分區可共用它。支撐每個初始組是一區、0 mm；第一層 Waler／Brace／CornerBrace 可共用一般 0 mm 區；第二層 Waler 另用 100 mm 區；Beam 用獨立 0 mm setting，不進一般分區。各區只填實際需要的 role slots。

名稱及 ID 用保留集合決定性配置；UI adapter 可把目前 Project 的只讀名稱集合交給 workflow，避免 Append 的自動初始名稱先天撞號。這不是改變 `support_design_import.py` 的碰撞政策：自訂碼／名稱若實際碰撞仍整筆拒絕，不能在交接時偷偷改使用者資料。

在 `review_design_materials()` 覆寫有效設計欄位之前，以來源 catalogue／工程資訊的只讀投影保留可取得的自動來源判讀與寬度。來源 HATCH RC、raw width、recognition provenance 屬辨識資訊；分區型式解析值是唯一設計材料。若目前沒有可用的來源材料欄位，UI 仍顯示可靠辨識寬度，不為猜出材料新增推測規則。續作重建從原 DXF／原辨識 facts 重建來源資訊，不從空設計材料反推。

UI 的設定、工程資訊及 Preview 顯示正常分區與高程；不新增預設警告、待確認標籤、強制開窗或初始化 toast。真實寬差、來源歧義與正式工程錯誤沿原規則。新增 UI 測試要驗證沒有額外提示，而不是刪掉原錯誤。

### D6：保留 lifecycle 決策並使 cache 有效性可檢查

成功初始化產出的 assignments、forms、zones、beam_settings 直接用既有 codec 保存。exact source subject 與已接受來源集合保護使用者改派、清空、排除及恢復；split／double 子構件依現有 lineage，絕不從 parent handles 擴散套值。新來源只在新集合中分組，不將已編輯來源拉回初始群組。

相同 fingerprint Resume 用已保存設定重建；舊版本 paused Review 缺值仍缺值，不能因新程式升級而補齊。changed-content recovery 沿原一對一映射及 requires_review，未映射不是新建授權。Completed Project Open／Save 不啟動重新辨識或初始化；Main 後續修改仍不回寫 completed Review。

cache identity 加入初始化／平面判側政策版本、目前用途／高程 context、來源 fingerprint／排除／保護、已接受人工決策及必要現有 tolerances。分區規劃還需對準本次新來源集合與 baseline；命中舊幾何 cache 不代表可以重跑初始化或復活已清空 assignment。舊政策 cache 無標記則重建。必要 metadata 限 runtime，不增加 wire-format 版本。

## Architecture Alignment

沿用現有架構，沒有新增 layer 或反向依賴：

- **DXF workflow**：`review_workflow.py` 擁有新來源判斷、私有交易、採用與生命周期。
- **DXF pure recognition／planning**：小型初始化／分區服務、`recognition.py`、`waler_contact_face.py` 擁有幾何政策與 typed evidence 權限，不操作檔案／UI。
- **Domain**：沿用 `member_design.py` 的設定 contract 與 `support_adjacency.py` 幾何工具，不引入 DXF／Tkinter。
- **Application／Infrastructure**：沿用 `support_design_import.py`、ProjectService 與 persistence 的同次 mapping／原子保存。
- **Presentation**：只提供 context、顯示正常設定與來源資訊，不自行計算分區或判側。

單一真相來源：設計高程／材料是正常 settings；來源身分是既有 canonical source／subject；正式 terminal identity 是同高程 topology；Waler 工程線是一份 final contact outcome。初始化 input 與平面 side evidence 都不建立第二份正式工程資料。

## 風險與取捨

| 風險 | 處理 |
| --- | --- |
| 0／100 是方便的初值，未必是真實工程標高 | 顯示實際數值、可正常修改，不新增提醒；不從圖面推測真實樓層 |
| 異高程相反側 member 使判側產生真衝突 | 沿原 unique-first／ambiguous，保留人工正式化，不投票強選 |
| 平面 evidence 逸出成正式連接 | typed 權限分流及 From／To、forbidden points、candidate adoption、associations 的否定測試 |
| 簡單分組與實際設計群組不同 | 普通可編輯分區；初始值不保證可計算，不改 Solver gate |
| cache／續作誤把已清空資料當新來源 | baseline、已接受來源集合、政策版本及 exact identity 的回歸矩陣 |
| 分兩次辨識增加耗時 | 重用純幾何 facts 與有效 cache，限制私有單調補齊，禁止無界重試；不靠放寬工程規則改善速度 |

## 相容性與導入

實作分階段先加入純服務與測試，再接 workflow 與 UI；正式發布前整合測試全部通過。沒有 schema migration，也不改舊檔載入。legacy／v1 的初始行為與手動資料維持；新 v2 Review 才採新初值／分區。跨高程判側是新的共同 DXF recognition policy，會在明確重新辨識時生效，不在 completed Open／Save 偷重算。

回退程式版本時保存資料仍使用原 schema；由於舊辨識政策不同，重新辨識可能需要原人工修正，不能聲稱舊版本可重現新判側 verdict。實作完成後更新 Domain、Workflow 及必要架構 owner／Solver 輸入說明，規劃階段不先改長期 truth。

## 驗證方式

依 tasks 執行純政策、workflow、UI、persistence、實檔及 boundary tests。重點是正式 v2 Y1A 4／15、第二層 100／member 0 的選面與零跨高程副作用、反向／重排／5°／1 mm 邊界、材料全空及來源資訊、刻意清空與續作保護、原子失敗與 Append。保留人工確認的原流程，不用修改 DXF 或案例 JSON 讓驗收通過。

沒有未決產品問題；內部模組／型式自動命名格式可在上述行為與既有唯一性契約內決定。

### D7：角撐確認使用既有精確 subject

本決策明確取代 main `dxf-corner-brace-repair-tool`「修補決策必須可追溯且安全重播」內確認 key 僅 role／handles 的條款；對應 delta 保留其餘原條件，不直接修改 main spec。

2026-11-09 使用者同意將此驗收阻擋納入同一 change。Y1A 的 52 個 CornerBrace 共用 26 個來源 handle；原確認 map 每個 root 只能存一個構件簽章，確認另一支會覆寫前一支。

ReviewItem 增加僅運行期間的角撐確認 subject 投影，由 `elevation_identity()` 已有的可靠 body geometry signature／repair subject 推導。確認仍逐構件，確認一支不確認 sibling；不另創 ordinal、顯示 ID、列舉順序或 nearest 身分。不更改工程幾何、認可資格或 shared／pair 定義。相同精確 subject 若仍有多個構件，不任選一支計算有效確認。

既有確認 map 的字串 key／signature 格式與 Review／Project 版本不變。非角撐與 paired joist 現有確認語意保留。舊 root 確認只有當目前恰有一個相符根來源角撐且原簽章完全匹配時可安全續用，輸出正規化為該精確 subject；多個 sibling 不從 root 擴散確認。無精確 child mapping 的 changed-content recovery 維持未確認，不靠根來源相同推定。same-fingerprint Resume／重新編號應保留精確 key 且有效 signature；幾何／材料／高程／問題狀態改變仍按原規則失效。

測試涵蓋兩個同 handle、不同 body subject 的角撐逐一確認不互覆；同 subject 真正碰撞不可任選；重排／改顯示編號／Pause Resume 保留；舊 root 單構件安全續用及多構件拒絕擴散；Y1A 全部必要構件確認後未確認數為 0。
