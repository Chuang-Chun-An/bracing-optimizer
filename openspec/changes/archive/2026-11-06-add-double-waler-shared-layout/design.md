# 雙圍令實作設計

## 閱讀導航

| 優先序 | 段落 | 實作者要確認的事 |
| --- | --- | --- |
| P0 現在必讀 1 | D1～D3 | 原組內拆兩支、穩定身分、工程線與接觸面分權 |
| P0 現在必讀 2 | D4～D6 | 分組唯一 truth、共同求解及所有成果旁路 |
| P1 實作前閱讀 | D7～D8、Architecture Alignment、Migration Plan | UI 草稿、來源恢復、格式與測試整合 |
| P2 需要時再讀 | 風險與取捨、各原 capability 的完整保留 Scenarios | 處理負向案例或既有回歸；Support 搜尋調參可先跳過 |

## 方案摘要

在既有來源分組後新增純雙圍令判讀，不重寫分組或一般單支 evaluator。Importer 把唯一兩支結果轉為兩個各自有身分的 Waler；canonical relationship stage 決定真實連接及配對工程線權限。Main 只持有每支正式 `SharedLayoutGroup`，從目前資料建立不可變的組合 context；共同求解、成果選用及人工編輯都使用同一份 context 與兩支原 evaluator。DXF 兩頁籤以一份 Workflow 草稿提交。

```text
existing source groups --> double recognition / original single recognition
  --> two source-backed children --> terminal relations / engineering-line authority
  --> Review pair settings --> Project Waler.SharedLayoutGroup
  --> common validation --> pair candidates --> atomic two-member results
```

## 決策對照

| 決策 | 選擇與理由 | 規格／任務 |
| --- | --- | --- |
| D1 | 在原組內量寬、整體對稱後分解，避免舊 442 mm 局部錯配 | 辨識「寬度分流」「對稱拆分」「每支來源資格」；tasks 1 |
| D2 | parent＋component identity，不只用 root handle 或 W* | 辨識「子構件身分」「來源生命週期」；tasks 2／8 |
| D3 | 真實接觸、伙伴外緣、無連接配置軸分權 | 辨識「工程線權限」、接觸面 delta；tasks 3 |
| D4 | Project rows 是分組唯一 truth；一致性留到全案驗證 | 共用「正式分組」「後期驗證」「連接資格」、row delta；tasks 4 |
| D5 | 新外層 pair orchestration 重用原搜尋／評估 | 共用「共同排列」「求解候選」、Single／Global deltas；tasks 5 |
| D6 | 組候選對應身分貫穿採用、選用、Editor 及計數 | 共用「成果採用」「材料計數」、Editor／Global deltas；tasks 6 |
| D7 | 同設定視窗雙頁籤、一份整體草稿 | 共用「DXF 設定」「解除」、雙路 delta；tasks 7 |
| D8 | Project schema 6、限定舊欄位適配及 exact-source 恢復 | 格式兩份 deltas、辨識生命週期／實圖；tasks 8／9 |

## 背景（Context）

問題與已確認產品規則見 [proposal.md](proposal.md)。本輪唯讀檢查的實際接點如下：

- `importer.py` 的 `_prepare_waler_block_sources()` 凍結圖塊單支候選／外框；頂層 LINE 在原 merge assemblies 與 duplicate-block-LINE 分流後經 `route_loose_waler_lines()`。`_characterize_waler_candidate_envelope()` 仍主要接收一個候選，不能只改成回傳較寬數字。
- `waler_loose_line_recognition.py` 已有固定 250／467、5／1／1 mm、distinct lines、最大基數對稱匹配與非等價 outcome 處理，可以抽取純幾何 helper，共享數學不代表改變原來源 eligibility。
- DXF `Waler` 有 `contact_face_state` 與 `engineering_line_authority`；目前 formal contact／可作排料工程線大致重合。雙側無連接要明確打開新配置權限，不得僅把 provisional 改成 formal。
- `project_data.py` 的 Waler 欄位只有 ID、四座標、規格、Remark，Strut 才有 SharedLayoutGroup；Domain Waler／mapper 也沒有此欄。Project serializer 現行版本 5，row shape 是嚴格比對。
- `WalerInputBuilder` 由正式 Strut／Brace references 與角撐衍生距離建立各支 forbidden points；「有沒有關係」不能由該陣列或 score 推論。
- `OptimizeWaler` 接一支 input，Single 最多五案、Global 使用 final-population profile；`OptimizeWalerGlobal` 目前逐支求候選並 Exact DP，沒有組的不可拆選擇。
- `double_support_settings.py` 已實作四欄正式清單、人工新增及草稿套用；應保留支撐功能，只改視窗容器及聯合交易邊界。
- 雙路支撐不只配對：`dxf_import/models.py` 的 Strut reverse conversion 會對齊端點／stations，`support.py` 以 ordered signature 及全部 local Jack centers 驗證共同排列，各 lane Column／Beam 仍有自己的投影。參考 [Domain 4.7](../../../../docs/DOMAIN.md#47-sharedlayoutgroup) 與 [主規格的方向 gate](../../../specs/support-adjacency/spec.md)。它不要求兩 lane 世界起點相同；既有匯入以先遇到成員定方向，不能宣稱已保證來源順序不影響整組起向。本案由來源組幾何先固定方向，只借鑑對齊及 local layout 模式，不搬入 Support 的分區、Column union、Jack 或 world projection frame。
- 結果由 `project_results.py`、`result_history.py`、`manual_result_history.py`、`result_validation_engineering.py` 與相關 projection／persistence 模組管理，不能只在新求解按鈕複製一次後放任其他路徑拆組。

## 目標與非目標（Goals / Non-Goals）

目標是每個來源／組合狀態有唯一 owner，幾何成功不等於規格已通過，且雙圍令入口與所有結果旁路使用同一合約。非目標包括通用多構件群組框架、重新分組全圖、為圍令新增型式系統、重寫 Support、改變既有單支評分或搜尋 tuning。

## 決策（Decisions）

### D1：原來源組內的純幾何分流

新增純 `double_waler_recognition.py`，接收現有 source group 的 immutable WCS primitives、usage 與已通過的來源整合 context，不讀 GUI、Project 或 Material Specs。明確政策為 700 mm trigger、50 mm 最大間隙、250／467 mm 單支寬度；其他完整長線資格引用原 5／1／1 mm 的數學語意，政策具名且不改共用容差。

先以來源長線的無向主要方向及完整縱向範圍建立候選 frames；沒有唯一無向主軸則不猜，同一主軸的正反表示不是兩個不同來源結果。長度至少 100 mm、兩端對齊及共同全長合格的 distinct lines 才能量整組 transverse span。此 span 只作 routing fact，不作任何實體 envelope。端板／短突出物不能放大 trigger。方向／軸 hypothesis 全部評估並正規化等價結果，不用最先看到的長線決定。

在 W>=700 的組尋找全組最高支持數、工程結果唯一的對稱軸。軸上 line 必須在數值精度內共線並具全長支持，不能以 1 mm 鏡射誤差當「軸上 band」。有 seam 時兩側分別選來源支持的完整單支外緣；無 seam 時列舉對稱內緣，整個共同範圍的間隙不得大於 50 mm。每半部仍完整評估對稱／競爭與 250～467 mm，不能跨整組軸取得外緣。實體 evidence 只能歸一支，seam 可被兩支共同引用；detail 最後才歸屬。

原可靠單支 HATCH／MLINE／精確單構件 authority 保留；雙圍令不能因 total width+中心線就強拆 RC。新結果與原單支失敗可以同次計算，但只由正確 authority 提交，失敗的雙分解不把競爭 local pair 變合法。對散線只接受原有 assembly 已包含的來源，不擴張 layer／root scope；沒有被原分組放一起的兩支本輪不會自動成組。

`_PreparedWalerBlock` 需能凍結 discriminated single／double／failed outcome，正式 recognition 重用一次結果；duplicate-LINE suppression 仍使用原本已證明的單支有限邊界資格，不因兩個 envelope 合成包圍框而擴權。舊單支 path 及 root 外 LINE 的保護不變。

拒絕：直接把 `[250,467]` 放寬成 934、直接切 bounding box 一半、修改原 merge 距離、用支撐位置挑外框。這些都不能證明兩支來源。

### D2：兩個子構件與可恢復身分

DXF model 新增雙圍令 assembly facts 與子構件 subject key，內容包含 exact parent source tuple、usage、geometry component signature／slot、有效高程來源。W*、組號及 instance order 只供呈現，不能作 replay key；shared seam 的重複 source handle 不構成重複構件。

Importer materialization、dedup、source catalogue、candidate points、source focus、`elevation_context` 與 `review_recovery_planner` 都要使用 component-aware key。借鑑 paired Joist 的 assembly／axis slot，但不照搬其材料或關聯規則。相同 WCS、反向 LINE、source permutation 得到同一實體集合；rotation／translation 得到幾何等價集合，不能依 slot 排序改變連接或材料規則。

原始 DXF exclusion 保留共同 parent 原子 scope；排除 parent 同時停用兩支，restore 再重建。每支人工材料／確認／工程線則以 child key 區分。舊 parent-only 的有效人工權限不能唯一映射到兩支時，保護優先，不把它複製兩份或自動換成新結果。

拒絕：僅使用 source_handles（同 root 會碰撞）、固定 W9／W10、把兩支硬寫成不同假 handle，或用 nearest first-match 恢復。

### D3：接觸面與排料權限分開

辨識先凍結兩個實體 envelopes，後續 canonical relation 才決定連接。對尚未有 authoritative identity 的 terminal，同一雙圍令內可在原資格合格的有限 faces 上，沿 terminal 朝 body 的方向比較先接觸表面；唯一近表面取得 relation。這不是對所有附近 Waler 使用 nearest endpoint：既有固定 identity、其他 Waler competition、pending／相等距離及任何原 gate 都保持。不得藉新配對放寬 Brace 兩端完整性或角撐 extension／coverage。

工程線權限分三類：

1. `automatic`／既有 `manual_repair`：有真實證據的既有接觸面，原 unique-first 不變。
2. `paired_face`：沒有關係的伙伴，根據有真實連接者的 normal，從**自身** outer faces 選同側，附帶 pair／owner signature；有合法 finite contact 幾何但不憑空宣告 member connection。
3. `paired_axis`：兩支都無有效或待解關係，使用各自來源支持的對稱中軸與共同縱向方向作排料基準，contact-face state 是 `not_applicable`，不是 `formal`。新增「有可用配置工程線」與「有正式 contact face」分開查詢；Project 幾何可以保存此配置軸，但 terminal／contact adjustment 不得把它當實體接觸證據。

第 3 類是雙圍令限定 Domain／Workflow 新語意，接觸面 deltas 明列例外。幾何雙支可以在上游建立 provisional span；沒有関係時 finalization 授權 paired_axis。新 terminal／角撐關係加入時，用 immutable 來源 faces 重驗，必要時改成正常／伙伴 face；不能用排料軸吸附新 terminal。下游 verdict 只控制連接資格／pair 可求解性，不反向選來源外框。

在辨識建立兩支工程線時，由已證明來源組的無向主軸決定一次有向起終次序：沿用 `geometry._ordered_line()` 的 WCS 端點 tuple 字典序固定主軸正向，再將每支自身有限工程線的兩端按此正向輸出。只交換端點表示，不平移、拉伸或複製另一支線。來源 LINE 反向、entity／handle／child 順序及顯示 ID 不參與方向選擇；接觸面 finalization、重建及 WCS→Project 轉換須保留這個有向端點對應。來源幾何真正多解仍走原 blocker，但兩支可一起反向不是端點歧義，不會因此擋住雙側無連接的合法組。此正規化只保證相同 WCS geometry 的來源表示不變性，不新增旋轉後材料尾側必須相同的要求。

`WalerConnectionFacts` 為 Application 的當前衍生事實：Strut／Brace 正式 ID references 加上角撐既有 provenance／terminal contribution。原始或未解關係另列 pending，不能以空 forbidden_points 當零關係。手動 Project 無 DXF 時依正式輸入判定；DXF contribution 來源失配則按既有 requires-review 處理。兩支都有關係只使組合求解 gate 失敗，不抹掉真實連接。

解除後移除 borrowed authority，保留各支原始 source axis／envelope facts 再重驗；無獨立正式權限者可以成待修來源，但不能刪掉一支。Completed Main 的清組保留使用者正式 XY，依原 input-change／binding-stale lifecycle 重驗，不在 UI 偷偷移動幾何。

拒絕：把沒有連接的伙伴刪掉、複製主支的 WCS 線、fake Strut／forbidden points、兩側都有連接時合併避讓，或把 paired_axis 的 contact state 標為 formal。

### D4：正式分組與後期驗證的唯一 owner

Waler row、Domain Waler 與 mapper 增加 `SharedLayoutGroup`／`shared_layout_group`。Project row 是唯一可變的工程分組 truth，DXF settings 只是在匯入時提供投影，Solver context／Domain group 都是目前 rows 的衍生物；角色命名空間分離，不能與 Strut 同號互連。

新增 pure Waler-group contract，在 `project_validation.py`、`WalerInputBuilder`、求解與候選採用入口重用。檢查恰兩支、有效且同高程、可對應縱向方向、原始長差<=5 mm、最終有效規格相同及關係存在性不為（有，有）。長差用原 L_geom，不用 int L_nom；nominal rounding 留給原單支 evaluator。對人工設定組號的幾何另沿既有來源／正式軸的平行資格評估，不能用人工字串豁免來源。Main 反向輸入視為完整工程方向變更，不靜默鏡射舊 station／成果。

方向 gate 讀目前正式 rows：兩支須沿可對應主軸同向，own Start 是對應起端、own End 是對應尾端，各支 station 從 own Start 增加。不得要求 Start 世界座標重合或新增縱向起點錯開上限。手動 Project 同樣使用目前正式軸，不回查 DXF 作另一份方向 truth；兩支一起反向仍可通過方向項，只有一支反向則在全案驗證定位兩支並提示修正，共同求解／新候選採用拒絕。合法格式仍可保存，歷史／選用保留並標 pending，舊候選／cache／Editor context stale；不以辨識的來源正規化偷偷改回 Main 正式方向。

單筆 editor 僅做原 intrinsic validation，暫時 singleton、不同規格可套用／保存；組合錯誤在全案及計算 gate 回報，定位兩支，不改另一支。既有空白規格 fallback 與 RC 排除維持；同為空白不新增相同規格以外的必填政策。新欄位不是新增圍令型式；將來型式若投影規格，contract 只讀投影後的有效 material_spec。

拒絕：DXF 提早鎖兩支規格、按組自動改另一支、UI 專用判斷、把 geometry recognition width 當設計材料規格。

### D5：共同候選在原搜尋與 evaluator 外層協調

新增 Application `OptimizeWalerPair` 與 immutable pair context，不把 DXF metadata 傳入 `wales.py`。先經 D4 驗證目前兩支正式方向／對應端，再由 context 引用兩支自身 start/end、length 與 own forbidden-point inputs；不在求解時重新選來源方向或鏡射 Main rows。有關係者提供原搜尋條件；兩支均無關係時，選 nominal length 較短者為候選生成基準，等長且 context 等價時僅用 deterministic ordering 取得可重現封裝，不創造接觸側，也不決定排列起向。

共同排列參考雙路支撐的 local ordered layout：同一 Steel sequence／joint stations 從各支對應起端分別累加，canonical tail adjustment 均在對應尾側，其後各接自身 Gap／End。起點沿縱向錯開也不搬動 geometry、不縮放 stations、不要求世界 joint planes 重合。每支原 evaluator 只接自身 local forbidden points、length 及材料；不複製／union 兩支禁接點、不反寫輸入，兩支皆合法才形成候選。共同 joint station 數字相同不代表各種工程輸入 station 都相同；尾端 resolver 仍各自執行。方向處理留在辨識及 Application 外層，單支 evaluator 不新增 pair semantics。不新增 PairLongitudinalFrame、共用 station origin 或等價 persisted model；如需 typed helper，只包當前 rows 衍生資料，不新增 schema／row 欄位或 station ownership。

基準支使用現有 `OptimizeWaler`、原 stages／seed／budget 和已存在的 final-population retention profile 取得完整保留候選，再以原 `evaluate_waler_plan()` 對兩支逐一評估。只保留兩支皆合法、ordered Steel sequence／joints／canonical tail adjustment 相同的 pair candidates，各自 Gap／allocation／score 保留；Single 最後才以現有單支 score 的和、共同 signature 作 deterministic 排序取最多五案。這是新增組合排序，單支公式／權重不變。有限候選中無共同解不宣稱工程無解，不偷偷加搜尋輪數。

特別保護 canonical tail：例如短支可用 adjustment 0 而長支必須 100，該 Steel sequence 不共用；不能為短支強選 100 以繞過既有 resolver。另找原集合其他候選或回報未找到。

Global 先形成 single／pair optimization units，pair option 展開兩份 physical candidates，材料 signature、原 local scores／regret 及 changed-member count 都按實體相加；再進原 lexicographic Exact DP。pair 的共同排列資格先於 material-signature merge，不能逐支壓成相同 counts 後失去不同排列。未分組逐支路徑、全 RC 行為及 objective 順序不變。

cache 新 schema marker 必須帶兩支完整有效 inputs、組員／目前正式方向與起終端對應／關係 owner、實際小數禁接點、配對 policy、兩支長度與材料／既有 stock context；group member、正式方向、角撐 contribution、材料或配對改變時不能命中舊單支 cache。不得把原 5700／5700.4 合併；不新增 persisted pair-frame version，ordered candidate 與當前 context 一起供採用 freshness 檢查。

拒絕：只複製主支 Top5 不重驗伙伴、對兩支各挑一案、將兩支長度取平均、為相差 5 mm 改 Gap 上限或 canonical tail 規則。

### D6：成果與所有旁路使用同一共同候選

新增 versioned group-candidate link（group identity、兩 member IDs、同一候選 event／plan 對應），保存在既有 result history 的 calculation／source metadata，不另存可變組員清單。選用／Editor 必須從目前 Project rows 重建組合 context，link 只用於確認哪兩個歷史 plans 是同次共同結果。

Single 從任一成員開啟均顯示兩支，套用一次 event 建兩筆 plans、一批次、兩支原子選用；Global 選擇及採用不拆 pair。歷史切換以同一 link 一起選兩支，缺對應則拒絕，不按材料相似或時間猜配。Editor 以同一 ordered draft 在兩支原 evaluator staging，確認覆寫對應 plans，不增歷史；invalid 可保存的舊政策保留，不能半組 commit。舊未分組歷史被 Main 新配組時保留但標組合 pending／mismatch，不自動造 link；要建立新共同成果須明確計算／採用。

`result_validation_engineering.py` 在單支 verdict 外新增共同排列／link／兩支資格檢查；目前非法或 pending 成果照原政策可檢視／匯出，不在載入時自動求解。修改任一支 input 或 group 仍保留成果與選用並標待驗證，取消合法 stale workers／清理 runtime caches 沿原生命週期。

Main 正式反向也是上述實質修改，不能鏡射舊 pieces／joints／tail 後視為仍有效。Single／Global 採用及 Editor 共用目前正式方向的 baseline；新 context 混向時依 D4 提示修正，舊 Editor 不得以「可保存 invalid draft」繞過已失效的 baseline 或方向 gate。

材料與輸出不新增群組乘數：兩筆實體結果各算一次，Waler inventory allocation 的現有採購提醒／非全案硬庫存政策不變。全域 counts／regret 自 pair 展開兩筆，Excel、DXF 及預覽也用兩支各自 geometry／Gap。

拒絕：第二份結果只有 UI 複製、每次打開 Editor 再找「最像」伙伴、清除舊歷史來維持一致、double counts 再乘二。

### D7：同視窗雙頁籤與解除交易

`DoubleSupportSettingsEditor` 改為共用容器（名稱可保留內部相容 wrapper），標題／入口「雙路支撐／雙圍令」，Notebook 頁名「支撐」「圍令」。支撐原四欄、搜尋下拉人工新增、來源／占用／失效流程保持。圍令頁只管理幾何已證明的自動配對及解除，四欄對應兩支圍令、來源、狀態；不新增 DXF 人工新增工具。

Workflow 新增 immutable combined-settings draft，含同一 baseline revision／fingerprint、支撐草稿、圍令解除 decisions。既有支撐 editor 行為轉成頁籤 controller，不做全檔重構。套用先在隔離副本重驗兩頁，完成所有辨識／關係／診斷／confirmation 重建後一次 commit；一頁失敗不提交另一頁。切頁不觸發新 baseline 或套用；取消／X／Escape 丟棄整窗草稿。

解除以 exact parent+child pair decision 保存，清兩支 Project 投影組號但保留來源／兩個 models，不能因 auto rebuild 立即配回。同組以後需要重建可由 Main 合法分組欄位重新設定，本輪不增加 DXF 隱藏 restore／manual add 入口。Source exclusion 還是 parent 原子範圍，與解除配對不同。

### D8：明確升版、來源恢復及驗證範圍

Project writer 上限改 6。載入 adapter 在原 schema 3 adapter 後、任何 ProjectDataModel／result-history hydration 前處理 known schema 3／4／5 Waler 空分組；只接受其原已知合法 row shape，缺本次新欄才補 `""`，已有合法字串保留，其他缺欄／未知欄／型別不修。schema 6 缺欄或非字串拒絕；missing／1／2 仍須已符合現行結構。版本分類與結構驗證分開，不把 current 壞檔降級。Open 不 dirty、不改來源、不重辨識，明確 Save／Save As 才寫 6，result format 1 不另升版。

Review 頂層版保留 2，增加明確 `double_waler_state.version=1` 的巢狀 pairing／解除定義及 child-subject metadata。保存意圖與幾何 facts，不把當前 valid verdict 當永久證明。same-fingerprint memory cache 附新 policy／來源狀態 signature，不相容即重建；disk Resume、restore 與 compatible recovery 共用 matcher。changed-content 需 parent assembly 及兩 child 一對一安全對應，否則保留 requires-review，不能轉移「有效」結果。主規格現有人工資料保護仍先決。

## Architecture Alignment

沿用現有 architecture，擴充明確工程合約，不改層級方向：

| 層／owner | 責任 |
| --- | --- |
| DXF pure recognition | W／對稱／子構件來源 facts，不讀 UI／材料／Solver |
| DXF canonical relationship／Workflow | 真實連接、paired authority、source replay、雙頁草稿原子提交 |
| ProjectDataModel／Domain | rows 為分組唯一 truth；pure 組合資格及 geometry facts |
| Application | 目前 pair context、共同候選 orchestration、history staging／cache／validation |
| Algorithms | 原 evaluator／search 及 group-aware DP option，不解讀 DXF |
| Infrastructure／Presentation | schema／檔案與輸出；顯示／草稿操作，不複製幾何或工程規則 |

依賴保持 Presentation → Application／DXF Workflow → Domain／pure recognition／Algorithms；Domain／Algorithms 不依賴 Tkinter、Importer 或 Infrastructure。

## 風險與取捨（Risks / Trade-offs）

- **原 grouping 沒把兩支放一起** → 本案不跨組重聚類；保留來源待處理，不能為增加辨識數改分組門檻。
- **軸線剛好是繪圖中心線** → 軸上線只是一項證據，必須同時完整證明兩個子構件；已知單支 authority 保護。
- **雙側無連接與舊 contact gate 衝突** → 新 paired_axis 權限及 not_applicable 狀態只允許排料，contact 使用者全部改成明確查詢，不能 globally 放寬 formal。
- **共享 parent 造成高程／人工權限碰撞** → child keys 貫穿 catalogue、conversion、replay、recovery；碰撞拒絕而非猜配。
- **來源反向與 Main 反向混淆** → 辨識統一方向後才成正式 rows；正式混向只提示修正並阻擋共同求解，不鏡射歷史，不為整組可反向新增歧義 blocker。
- **有限搜尋 miss 共同候選** → 保留完整 profile 後才雙支重驗及 Top5，明示本輪未找到；不增加 tuning 或宣稱完備解。
- **成果從旁路拆組或庫存算少** → 一份共同候選 link＋原子兩筆 adoption／selection／Editor，DP counts 與 export 實體計數測試。
- **schema 6 破壞舊專案** → 舊版 fixtures 不重錄，已知版本限定適配及位元不變／失敗 rollback 測試；舊版程式明確拒絕新版本。

## 部署與回復（Migration Plan）

依 tasks 先完成純來源／Domain contract 與隔離測試，再逐層接辨識身分、canonical relationships、UI 及求解旁路；正式端到端驗收前必須完成 schema adapter；不能在只接一半的版本寫出兩支共用但旁路可拆的成果。使用舊 Project／DXF 副本驗證 round-trip 後才做正式包驗收。成功保存 schema 6 後不提供降版覆寫工具；若回到舊程式，用保留的原 schema 3／4／5 檔或既有備份，不能只改版本號丟掉 group／plans。原 Save temporary／replace／backup 流程保持。

驗證依 tasks 先 focused、再 DXF／Solver／persistence／UI boundary 與全案 regression，最後 OpenSpec implementation verify；實作驗證後更新長期 Domain／Solver／Architecture／Workflow 及 README。此文件保留設計依據；實際完成項目與已知限制見 [implementation-verification.md](implementation-verification.md)，不能將本設計文字當成完整 suite 全綠的證明。

## 待決事項（Open Questions）

沒有待使用者裁決的工程數值或產品行為。內部型別命名、頁籤 controller 檔名及測試 fixture helper 屬實作選擇；若需改變已確認的 700／50／250～467／5 mm、來源分組、規格驗證時機、連接組合或新增 DXF 人工工具，必須回報並修訂 proposal／specs 後再實作。

查證發現 `dxf-double-support-recognition` 主規格仍有 initial Zoning 歷史用語，但現行 `support-adjacency`、實作與測試要求新匯入 Zoning 留白。此落差不屬本 change，不修改雙路主規格、archive 或其他 active change，也不將其自動分區語意帶入雙圍令。
