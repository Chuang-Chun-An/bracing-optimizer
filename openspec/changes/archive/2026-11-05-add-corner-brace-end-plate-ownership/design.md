# 完整端板歸屬的技術設計

## 閱讀導航

| 優先序 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 「方案摘要」、D1～D2 | 理解完整外框與唯一本體歸屬如何成立。 |
| P0 現在必讀 2 | D3～D4 | 確認只排除有證據的附屬候選，既有端板及錯誤處理不變。 |
| P1 實作前閱讀 | D5、「Architecture Alignment」、「相容性與保存影響」；兩份 delta spec | 實作位置、單一證據來源及驗證順序。 |
| P2 需要時再讀 | 「風險與取捨」、「遷移與回復」；主規格角撐修補與高程／來源契約 | 查疑難案例及既有旁路。Solver 與圍令演算法可先跳過。 |

## 方案摘要

保留現有全部 RailTrack／body hypotheses 列舉。先建立原始有限線段圖，再對每個 body／terminal 驗證完整外框的端部錨定，才進入附屬判定與歸屬圖；對互相影響的連通群組求唯一、無循環的完整分解。僅篩除已證明附屬的獨立 body-hypothesis eligibility；原始線、舊端板線證據與宿主 body 幾何都保留。其餘本體沿用既有 relationship assessment，不能從工程連接結果倒推幾何分解。

本案涉及幾何證據、候選選擇與診斷產生的跨模組契約，因此需要本設計文件；不引入新的架構模式或第三方幾何套件。

## 決策對照

| Decision | 選擇／原因 | 對應規格及任務 |
| --- | --- | --- |
| D1 | 原始有限來源圖與 body／terminal 錨定外框；一般閉合輪廓不先算端板 | 新 spec「原始有限線段必須支持完整封閉端板外框」；Tasks 1 |
| D2 | 實際 polygon 全段包含、完整本體支持與逐群組唯一分解 | 新 spec「端板必須有唯一本體歸屬」「僅排除已證明的端板附屬本體假設」；Tasks 2 |
| D3 | 以結構化 immutable 證據排除假候選，保留原始資料 | 新 spec「僅排除已證明的端板附屬本體假設」、本體列舉 delta；Tasks 3 |
| D4 | 舊端板線、缺口及工程門檻完全沿用；沒有新證據就維持舊結果 | 新 spec「既有端板與工程資格保持相容」；Tasks 3～4 |
| D5 | 真實 DXF 與合成反例分層驗收，隔離圍令問題 | 全部規格 Scenario；Tasks 4～5 |

## 現況與限制（Context）

動機及名詞見 [proposal](proposal.md)。本設計依目前程式觀察：

- `corner_brace_recognition.py::build_corner_brace_body_hypotheses` 建立 body 並呼叫 `_terminal_plates`；其輸出是端板線，不是板件外框。
- `select_corner_brace_body_outcome` 依 shared fragments 建競爭集合，並搜尋可同時保留的集合；A 與不共用 fragments 的端板短邊 B／C 可能一起留下。
- `recognition.py::_corner_brace_candidates_from_group` 為每個 selected body 建候選；未選 fragment 仍作 finite occluding lines。之後 `_refine_corner_brace_axis_intersections` 對每個候選各自要求唯一合法 relationship。
- `_occluders_for_gap` 對符合舊端板身分的 terminal gap 線使用 endpoint tolerance（目前 50 mm），一般斜交線使用 collinear tolerance（25 mm）。本案不調整這段行為，也不處理現行規格／實作其他歷史差異。
- 端點來源展開可能有浮點近重疊；完整輪廓判定不能把 repeated LINE 數量當獨立證據，也不能沿用 25／50 mm 整併來補邊。

## 目標與非目標（Goals / Non-Goals）

目標是增加可獨立測試的純幾何分類，讓附屬假候選在本體選擇及其錯誤產生之前退出。只有來源證據可授權此事，不新增角撐工程資格，也不讓後續 UI、repair 或 Waler truth 反向決定 body rails。

不做輪廓殘線重建、端板模板、通用多邊形識別平台、選擇最長本體的捷徑、缺口容差重設、全案錯誤清理或已保存 Project 遷移。

## 決策（Decisions）

### D1：先建立來源圖，再驗證端部錨定的完整外框

輸入為同一 `_GeometryGroup`／exact source 的原始 source segments，而不是已套用 25 mm track offsets 或 50 mm seam 合併的 supporting lines。沿用現有來源展開，不新增曲線離散化來假造可閉合直線輪廓。

在 `corner_brace_recognition.py` 增加小型 pure helper；若需分檔，限定為同子系統的端板幾何 helper，沒有 IO 或 UI 依賴。

1. 將端點及實際有限交點建立 planar graph。以具名的數值精度 `1e-6 mm` 正規化等價座標，與現有 `geometry.py` 的數值精度量級一致；**不用**從 Waler 模組匯入 domain-specific policy。
2. 數值節點群組的最大兩點距離須 `<= 1e-6 mm`，避免 transitive chaining 把實際缺口接起來。重疊線可分段、合併等價支持，但每條外邊必須由原始有限線段聯集全長覆蓋。
3. 圖可列舉／快取一般 bounded contours，排除退化及自交；這仍是來源幾何索引，不是端板候選集合。內部細線／等價共線分割不算不同板型；只有幾何外邊界及其原始支持等價才合併。
4. 對完整列舉的每個本體 A、每個端部 T 與輪廓 P，逐一驗證下列錨定條件。不能先選 A 為 winner。只有通過的 `(A, T, P)` 可進入端板歸屬圖及端板歧義計數。

**端部錨定條件**：P 與 A 同 exact source；P 位於 A 的單一有限端部，不在中段、不包住 A 全體或兩端。A 的兩條 selected rails 各以原始有限支持與 P 邊界形成直接 junction；不能用 supporting line 外插、中心線交會、25／50 mm 接近或最近點吸附代替。相對於 A 的 canonical 軸向，兩側的 junction 都屬同一端 T，兩 rail 的板外支持均往另一端延續；不能靠把中段截取成端部滿足條件。軸向只辨認端別，不能代替 D2 的 polygon containment。

兩 rail 都須有可追溯至原始有限段的真正板外 continuation：扣除 P 後的支持在原圖確實存在，長度超過 `1e-6 mm` 的數值等價範圍。正規化、交點切分、overlap 差分或重複浮點尾巴製造的微小殘段不算；須核對正規化前支持及等價覆蓋。這不是新增最小板外長度，不引入 1／5／25／50 mm 門檻。

同一 A／T 若有多個通過錨定、非等價且會改變歸屬的 P，該相關分解未證明；不能以面積、邊數或順序選 winner。A 本體的閉合輪廓、包住 A＋端板的大輪廓及不具雙 rail 同端錨定的內部小面，不能僅因閉合就造成端板歧義；其他通過錨定的輪廓則必須納入，不能任意忽略。

此 `1e-6 mm` 是本提案採用的數值精度上限，不是板件缺口放寬。不得重用 Waler 有限 closure、支撐既有 endpoint clustering、最短路徑補線或形狀相似度。通過錨定的完整外框仍須通過 D2 才有附屬排除權限。

**Rejected alternatives**：要求單一 closed polyline 會漏掉完整 LINE 外框；使用 25／50 mm 對縫或模板會違反使用者選定的無殘線推定邊界。

### D2：對全部假設求一致、唯一的端板歸屬

宿主及附屬候選都來自未裁減的完整 body hypotheses。依下列五階段建立證據，階段之間只傳來源幾何，不使用 relationship outcome：

| 階段 | 輸入與輸出 | 權限 |
| --- | --- | --- |
| A 原始來源圖 | 原始有限段、有限交點、等價覆蓋及 provenance | 可快取一般閉合輪廓，不能直接當端板 |
| B 端部錨定外框 | 全部 A／T 與 D1 合格 P 的 tuple | 只有此集合能進入端板歸屬／歧義圖 |
| C 附屬關係 | tuple、B 的完整本體支持與相關反證 | 建立可能的 B 附屬於 A／T／P，尚不刪除假設 |
| D 完整歸屬分解 | 每個互相影響 component 的全部關係與競爭解釋 | 等價合併後唯一且無循環才證明 |
| E 原本體選擇 | 完整列舉集合減去 D 已證明的附屬 eligibility | 沿用原選擇及後續工程／診斷，不改原始資料 |

**實際 polygon containment**：P 的閉合多邊形區域包含邊界。B 每個原始支持 fragment 的全長均須在此區域內，並由該端板解釋。可將有限段按真實邊界交點分割檢查所有區間；不得裁去板外部分再排除整個 B。AABB／OBB 只可提前否定，不能證明包含；convex hull、端點或中點、投影區間、25／50 mm 擴張、拓樸補洞均不能代替。凹形 P 即使包含線段兩端，線段中段穿出仍須保留 B。只允許 D1 同一數值精度，不新增 containment margin。

**完整本體支持與反證的操作界線**：目前 `BodyGeometryEvidence.fragments` 僅是 selected track pair 的 union，不能把該欄位等同全部反證檢查，也不能改成整個 source。新增 derived assessment 記錄每個 fragment／有限區間與 body signature 的關聯及理由：

1. B 的 selected tracks 全部原始有限支持，以及同一 rail 解釋的等價支持，屬 B 直接支持。正規化後 supporting line 或 seam 不算新增原始支持。
2. 原始幾何中，與 B 某 rail 的有限支持以數值精度內直接相接／重疊、沿同一 rail 延續的有限區間，須沿該 rail 追蹤至原始支持真正中斷為止；這些 continuation 不能因未被選入 B 的 pair 就遺漏。不以舊 25／50 mm 門檻跨缺口或收納僅靠近的線。
3. 完整列舉中與 B 共用非零有限 rail 支持、主張該支持屬於獨立本體的其他非等價 body／track 分解，須以「競爭解釋」關聯記錄其來源、共用支持與獨立延續；不能先消掉再驗證 B。此關聯不是把其他 body 的所有線一律併為 B 的支持。若同一完整分解可將該支持一致解釋為 A／P 或其他獨立真本體，單純共邊不自動構成 B 的獨立反證。B 的板內 pair 原本可被列舉，也不單獨算獨立反證；須有不能被該端板解釋的本體支持／競爭延續，仍使 B 的獨立解釋可行，才保持未證明。
4. 任一支持 B 本體解釋的有限部分超出 P，或相關競爭解釋不能在同一歸屬分解中排除，就保留 B。影響排除結果的成員／解釋若無法證明，也保留 B。無直接支持／競爭關聯的外部細節、文字、另一真本體或僅支持其他解釋的線，不能單因同 exact source 就保護 B。

**逐 component 的完整分解**：以 body、terminal、合格 P 及上述支持／競爭關聯建立歸屬圖。同一 body 參與多個關係、同一端的不同合格 P、同一 P 的不同宿主、共用有限支持的互斥解釋，以及附屬／宿主依賴均連邊；其傳遞閉包才是互相影響的 component。不同 exact source 不連邊，單純同來源、空間靠近或無關線段相接不足以連邊。每個 component 須同時處理同板多宿主、同端多板、循環、重疊分解、競爭獨立本體及真多本體；僅有表示或共線切分差異的等價解釋可合併。

只有整個 component 的端板角色、宿主／端部、附屬資格及證據分配具有唯一一致、無循環解釋時，才一次採用其中已證明的附屬分類。無解、多解或反證未排除的 component 保持全部原假設；不牽連其他無交互依賴的 component。不得逐個刪 B 後讓 A 看似唯一，也不得用「保留本體較少／較多」、最長或連接成功的分數選分解。將 B 標為附屬不是可任意開關的選項：只有 C 條件全部成立且反證均被一致解釋的關係才有此權限。

此步驟不讀 Waler／Strut、工程連接成敗、顏色、名稱或高程數值。允許多個真本體在同一圖塊各有自己的端板。端板外框的物理支持可與宿主封邊共用，不因 shared edge 自動賦予或取消權限。

**Rejected alternatives**：一來源一支、先選最長 A、以連接成功者當 A，會破壞 Y1A 多本體或既有 body-first 契約。單純包含於任意封閉區域也不足以證明端板。

### D3：在本體選擇前採用分類，保持單一證據來源

建議以私有 frozen dataclasses 表達 `EndPlateOutlineEvidence`、`EndPlateOwnershipAssessment` 及分類結果；具體名稱可在實作時調整。它們保存 exact source、原始 segment IDs／有限支持、宿主／terminal／polygon、雙 junction 與板外 continuation provenance、B 支持成員與競爭關聯、component 分解及被排除 body signatures、已證明／未證明原因；只保存來源幾何事實，不放工程 relationship outcome。

接入點在 `_corner_brace_candidates_from_group`：

1. 照常建立完整 body hypotheses 及原 `terminal_plate_evidence`。
2. 執行 D2 的來源圖、端部錨定、附屬關係及逐 component 完整分解，先完成整個相關集合的判斷。
3. 僅將證明為附屬的 body 從 `select_corner_brace_body_outcome` 的輸入移除；原列舉結果及證據保留供測試／追溯。
4. 對剩餘集合沿用原選擇、relationship refinement 及診斷，包括仍競爭／未解的假設；不能因未通過本案而先假定它是真本體或假候選。

Suppression 的唯一目標是衍生 body hypothesis 的獨立資格，不是 DXF LINE、fragment、source handle／root、工程關聯、已保存 subject 或人工排除決策。舊 body signature、rails、width、midline 及 `terminal_plate_evidence` 不因歸屬重算或替換。原始 source segments 保留，包括作為 occluder／Preview 的線。同一 source 中 A、真本體 D、其他競爭／未解假設仍依原流程保留其診斷。不要先生成錯誤再按 code、handle 或 source 清理；過濾發生在本體選擇、relationship 與診斷之前。

結構化 pure 結果是唯一判定來源。若需要對外追溯，經既有 `EntityDebugInfo.detail` 輸出來源／body／輪廓及理由摘要（可一次序列化結構化欄位），不擴充保存 contract；任何下游不得解析該文字重建判斷。診斷與候選產生使用同一 typed 結果，UI／repair 不另算第二套。

**Rejected alternatives**：刪除端板原線會失去遮蔽與來源證據；事後清除 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED` 全類錯誤會隱藏真實未連接角撐；修改 body signature 會影響 repair／高程／續作身分。

### D4：保持舊端板線、來源及工程契約

`_terminal_plates`、`_occluders_for_gap` 及其角度／距離條件原封保留。新完整輪廓不能替代舊端板線集合，也不能把整個 polygon 的所有邊都賦予舊 terminal-occluder 特權。沒有新外框或歸屬未決時，分類為「本案未證明」，不新增 blocker、不把既有 blocker 改為成功，繼續原處理。

Geometry suppression 不因工程連接失敗而變更；A 仍須通過自己的全部 engineering gates。端板證明不授權改變其他角色或通過來源／高程保護；既有獨立 subject、人工決策及 staged replay 保護仍優先，不以高程數值反推幾何。

新證據僅在辨識時由當前 active source 重建。排除／還原、Pause／Resume、fingerprint recovery 及 manual reference-template 依既有流程執行；不得把舊 suppression 清冊當作新來源的 authority。若既有復原路徑無法保留必要人工／高程契約，應保留原未解處理並回報，不因本案強制刪除 subject。

### D5：以真實輪廓及反例驗證，不把全案成功當作本案證明

驗收分四層：

1. 程式化完整外框與反例：LINE／polyline、重疊、內部線、凹形、缺口、自交、非端部、多宿主、循環、部分落在板內，以及 `1e-6 mm` 的內／等／外邊界。必測 A 本體閉合輪廓＋真正端部小板＋A／板大輪廓＋內部小面，只有通過錨定者才算端板競爭；另外測兩個確實通過錨定的非等價 P 保留歧義。包含反例包括 bbox 內而 polygon 外、凹形兩端在內而中段在外。本體支持反例包括 selected pair 在板內但真同 rail continuation／競爭獨立分解在板外，以及無關外部線不保護 B。延伸測真正原始有限支持與浮點尾巴／切分 sliver 的區別，不引入工程長度門檻。原序／亂序／反向／剛體平移旋轉須幾何等價。
2. body 層：完整 A＋端板 B／C 正例排除附屬；真實雙本體保留；同端多板、重疊分解及循環保持未證明；同 source 的獨立已證明群組不受另一歧義群組影響。無端板及殘缺端板照舊；舊端板線集合及缺口 assessment 對照保持相同。
3. relationship 層：受控正確有限 Waler／Strut 上，證明 A 可成立且沒有附屬假候選錯誤；移除或競爭 Waler 時，A 的正確 blocker 必須保留。人工 reference-template authority 不變。
4. 五份 DXF：直接使用 `tests/sample_dxf_assets.py` 的現有資產，不另複製 DXF。記錄下列 per-source 清冊與 focused integration 結果。

| 素材／例子 | 驗證目的 |
| --- | --- |
| Y05 第三層 `1635`、`16C5` | 逐筆交付下述完整證據鏈；任一層失敗就保留對應 B／C，不只比對錯誤數 |
| Y05 第三層中央 60 與其餘 16 個角撐來源 | 按已證明附屬／無端部錨定外框／外框不完整／宿主歧義／獨立本體反證／真正多本體列出原因；不強制所有來源通過 |
| Y05 第一層 `101E`、`1081`、`104C`、`F9E`、`FB7` | 完整、單端殘線、遮蔽及既有未解結果；保留舊 CB58 工程關聯 |
| Y1A `JIB40` 及 Y29 第一層 `JIB40-2`／`JIB40-4` | 同 root 多本體及開放端部；既有合法本體不因端板歸屬消失 |
| Y29_test 四邊外框 | 沒有獨立端板細節仍依舊成立；重合 Waler identities 維持競爭 |
| 第三層 `20DF` 及合成誤繪／未知用途來源 | 不將圖塊名稱作工程真相或自動略過授權 |

原始 DXF 的全案問題可能包含獨立圍令／工程問題；另用固定正確 finite faces 的記憶體測試隔離本案。不得在 production 更改圍令來讓端板測試通過。若 `1635`／`16C5` 的實際輪廓不能符合完整條件，記錄實際缺口或競爭並回報，不調寬閉合值。

**Y05 必交證據鏈**：exact source 原始 fragments → 全列舉中的宿主 A signature／selected pair → 特定 terminal T → 錨定完整 P 與逐邊原始有限覆蓋 → 兩個直接 rail junction → 兩 rail 真正板外 continuation → B／C 全部本體支持可被 P 解釋 → 相關獨立本體反證均排除 → component 唯一無循環分解 → 僅移除 B／C 獨立資格 → A signature／rails／width／midline 前後相同 → A 及其他保留假設的下游 blocker 照舊。未證明者保留失敗層、來源與原因，不能反向用 B／C 錯誤消失宣稱證明成立。

## Architecture Alignment

沿用既有架構：DXF Presentation → Workflow → recognition pure operations → models／geometry。演算法與證據位於 `dxf_import` recognition 層，不放 UI、Application Project rows、Domain 或 Solver。Importer 只傳入 source 與整合結果，不判定新規則。

新增分類與舊 body evidence 均屬來源幾何；`BodyRelationshipAssessment` 繼續獨立保存工程關聯結果。`corner_brace_repair.py` 重用原 body／relationship authority，不重新選 rails 或產生端板歸屬。無新增 Domain → Infrastructure／GUI 或反向 stage 依賴。

## 相容性與保存影響

- 沒有 schema migration，Project rows、`DXFImportResult` 的既有必要欄位及正式保存格式保持不變；新分類是 derived recognition data。
- 已完成 Project 不因本案自動重算。新匯入及既有 Review 主動重新辨識使用新分類，人工／來源保護照原契約。
- 排除附屬候選可能減少未解項目，但不宣稱顯示 ID 穩定；所有追溯與重播沿用來源／body 身分，不能按列表位置轉移人工決策。
- 無新 UI 設定、圖層預設或外部依賴。

## 風險與取捨（Risks / Trade-offs）

- 完整外框要求使殘缺端板仍可能產生 B／C 錯誤 → 這是使用者選定的保守結果，保留既有流程及具體原因。
- 任意封閉構件可能被當成端板 → 同來源、單端雙 rail junction、板外本體支持、全 fragment 包含、唯一且無循環歸屬共同限制；不憑名稱、尺寸短或未連接略過。
- 全輪廓／歸屬列舉成本 → 使用 exact-source／terminal bounds 及 graph components 分解，僅做不影響 eligibility 的索引；不得新增 candidate cap 或順序捷徑。
- 舊端板線與新輪廓混為一談 → 分開 immutable 證據及用途，直接比對舊 evidence／assessment 的回歸結果。
- 與同時進行的圍令 changes 共用 Importer → 每步重讀現行程式，只在角撐接入點最小修改，不覆寫其他工作。

## 遷移與回復（Migration Plan）

無資料遷移。先加入 pure helper／測試，再接本體選擇邊界，通過 focused、五素材及相關 boundary／workflow regressions 後更新 `docs/WORKFLOW.md`。回復時撤回新分類接入及新 helper，原始資料、舊端板線與保存檔不需還原或轉換。

## 尚未決事項

沒有需改變使用者行為的待決問題。私有資料型別及 graph 索引可在實作時選擇；不得藉此變更數值邊界、閉合資格、唯一歸屬或來源失敗語意。
