# single-support-reoptimization Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「只重算指定支撐或完整雙路單位」「局部檢核不得冒充完整分區最佳解」「首次成果須以既有格式保存並可接續」。鄰支選法見 [support-adjacency 增補](../support-adjacency/spec.md)。
- **P1 實作前閱讀**：操作與交易讀「方案必須先暫存預覽再明確套用」「套用前必須確認目前工程與鄰支快照」「採用只替換目標並更新衍生資訊」；搜尋讀「先保留一百候選再檢查已勾鄰支」「按目標單支分數提供最多五個不同方案」；保存讀「局部檢核不保存且沿用既有成果保存契約」。
- **P2 需要時再讀**：RequiredJoints、Jack／Shim、投影數值規則參考既有主規格；可先跳過 Waler、DXF recognition 及全域搜尋調參。

## Purpose

定義已指定分區的支撐，如何在尚無成果時首次計算，或在已有成果時以其他已勾布局作為固定鄰支條件重算一支或完整雙路單位，提供最多五個可比較方案。只有明確套用才新增／替換正式布局，後續可逐支接續；包含候選篩選、分數排序、Dialog 局部檢核及部分成果生命週期。局部明細不持久化，逐支補齊不等於完成分區最佳化。

## Requirements

### Requirement: 只重算指定支撐或完整雙路單位

系統 SHALL 在主畫面「工程配置 → 支撐」操作工具列由左至右提供「單支支撐配置」「分區支撐配置」兩個獨立按鈕，比照圍令由左至右的「單支圍令配置」「全部圍令配置」，統一採用「範圍＋構件＋配置」命名及單支在左的排列方式。「單支支撐配置」SHALL 提供首次單支計算及既有單支重算流程；「分區支撐配置」SHALL 繼續開啟原整組／分區求解。單支支撐按鈕 MUST NOT 放在既有 Support Solver、人工 Editor 或分析結果操作區內；使用者 SHALL 可從工程配置的支撐介面直接啟動單支流程，該按鈕 SHALL 僅隨該工程配置支撐介面顯示，不出現在圍令、斜撐、材料或分析結果介面。

Workflow Rule：使用者 SHALL 明確選擇目前同一非空 Zoning 的目標 physical 支撐。不論該分區尚無成果、已有完整或保留的部分成果，目標本身均可以缺少成果或未勾選。分區尚無可接續成果時 SHALL 允許首次單支計算，不要求先執行分區求解，也不要求其他分區沒有成果。已有一個可接續成果時 SHALL 接續它；多個時 SHALL 明確選擇，不另開首次成果繞過來源選擇。

若屬 SharedLayoutGroup，系統 SHALL 明示兩支 IDs 並將完整兩支作為搜尋及原子替換單位，沿用共同排列、各 lane 自身工程限制與實體材料計數；MUST NOT 只替換其中一支或把 partner 當外部鄰支。目標不存在、未分區、共同布局關係不合法或未通過既有基本／操作準備驗證時 SHALL 拒絕並保留正式狀態，不隱式分區或跨區搜尋。已有相關成果但資料無法可靠解析時 SHALL 顯示原因，MUST NOT 偽裝成沒有成果而繞過檢查。鄰支方案的勾選來源 SHALL 仍取正式分析結果，不因入口移動而改用工程資訊表的 row selection。首次計算沿同一分區完整幾何建立方向與排序，MUST NOT 藉刪除其他 Project 支撐來略過分區幾何限制。

#### Scenario: 工程配置支撐有並列的兩個入口
- **WHEN** 使用者切換到主畫面「工程配置 → 支撐」
- **THEN** SHALL 由左至右看到「單支支撐配置」「分區支撐配置」兩個獨立按鈕，前者直接開啟單支流程，後者維持原分區選擇與整組求解

#### Scenario: 入口隨工程配置支撐介面切換
- **WHEN** 使用者切換至工程配置的圍令／斜撐、材料設定或分析結果
- **THEN** 新單支支撐按鈕 SHALL 隱藏，圍令原單根／全部按鈕及既有其他操作維持原行為；分析結果的勾選仍是固定鄰支方案來源

#### Scenario: 同一分區有多個成果容器
- **WHEN** 目標目前同一分區可接續的正式成果容器有兩個或以上
- **THEN** 入口 SHALL 列出可辨識的來源，要求使用者明確選擇本次替換的容器，未選擇或取消時不建立搜尋／套用；MUST NOT 自動取第一個、最新或最低分容器，其他容器維持不變

#### Scenario: 修改後目標缺少成果
- **WHEN** Z1 保留 S1／S3 成果，S2 因修改設定已被清除，使用者指定 S2 重算
- **THEN** SHALL 使用目前 S2 工程設定生成候選，保留 S1／S3 布局，不要求先有 S2 原方案

#### Scenario: 目標未勾選
- **WHEN** 目標 S2 有成果但未勾選，使用者指定它重算
- **THEN** SHALL 將 S2 作為必定參與本次搜尋的目標，而非因未勾選把它排除

#### Scenario: 選到雙路其中一支
- **WHEN** S2a／S2b 為合法雙路，使用者選 S2a
- **THEN** SHALL 顯示會更新兩支，候選完整通過兩 lane 條件且共用 ordered pieces，各自 Gap／score／issues 分開計算

#### Scenario: 沒有可接續的分區成果
- **WHEN** 目標已有非空分區、通過既有驗證，但該分區沒有完整或部分成果容器
- **THEN** SHALL 允許首次單支計算，不要求先取得分區成果；開啟與計算階段不建立正式空容器，只有成功套用才新增成果

#### Scenario: DXF 匯入後首次單支計算
- **WHEN** DXF 已完成 Review 並匯入，使用者已指定目標的非空分區，資料通過既有驗證，該區沒有任何完整／部分成果
- **THEN** SHALL 允許開啟單支計算及生成目標候選，不呼叫分區求解或要求先取得分區成果；兩側均無已勾成果時顯示無鄰支／間距不適用，仍檢查目標自身全部工程與自動條件

#### Scenario: 其他分區已有成果
- **WHEN** Z2 已有成果，但選定 Z1 沒有可接續成果且驗證通過
- **THEN** SHALL 允許首次計算 Z1 的目標，保留 Z2 成果與可見性

#### Scenario: 單支計算準備尚未就緒
- **WHEN** 選擇目標後，該次單支操作因未指定分區、材料或幾何等求解準備條件被阻擋
- **THEN** SHALL 以主視窗所屬的提示對話框顯示本次阻擋原因並保留執行訊息紀錄，不建立 worker，不更改成果或 cache；未分區時只要求指定分區，不要求先計算分區

### Requirement: 先保留一百候選再檢查已勾鄰支

Search Heuristic：系統 SHALL 沿用既有單支候選生成、材料多樣性與自動條件，每支最多保留 100 個候選後才套用本次固定鄰支間距 filter。RequiredJoints 非空與普通路徑 SHALL 各自沿原受限制／普通流程；雙路 SHALL 先取兩支各自保留池的共同完整排列，再檢查外部鄰支。MUST NOT 將鄰支 spacing 注入原 DP／beam／保留排序、提高候選數、改 seed／權重／束寬，或因篩後不足五個另擴大搜尋。目標自身 Jack、Shim、接點、Gap、材料與自動 target 條件 SHALL 在最終候選中全部成立；工程 invalid fallback MUST NOT 成為可套用選項。

#### Scenario: 一百個候選中八十個違反鄰支間距
- **WHEN** 原流程保留 100 個目標候選，其中 80 個違反固定鄰支間距
- **THEN** SHALL 在這 100 個中移除 80 個，再從剩餘合法方案排序，不為補足更多選項擴搜

#### Scenario: 有必要接點設定
- **WHEN** 目標任一 RequiredJoints 槽啟用
- **THEN** SHALL 沿用受限制生成、不可達預檢及兩 lane own-context 規則，保留池完成後才做本次外部 spacing filter

#### Scenario: 雙路候選交集不足
- **WHEN** 兩 lane 各有最多 100 個候選，但共同完整排列只有兩個
- **THEN** SHALL 只檢查這兩個共同排列，不取聯集或放寬任一 lane 條件

### Requirement: 全部適用 Jack 配對都必須通過五百毫米

Engineering Hard Constraint：依本 change 的勾選鄰接契約，目標單位與每側固定鄰支的全部適用 physical Jack Cartesian pairs SHALL 比較實際中心沿共同支撐方向的投影間距，要求 `>= 500 mm`，`=500` 接受、`<500` 排除。不以區域、Jack ordinal、local center 直接差、平面 Euclidean 距離或平均 lane 位置替代。兩側均存在時 SHALL 同時通過；無鄰支只省略該側。既有 certified numeric predicate SHALL 為唯一邊界判定，無法認證 SHALL 中止本次操作並保留正式狀態，不把不確定候選當合法或以零方案掩蓋。

#### Scenario: 邊界與跨區
- **WHEN** 一個候選對鄰支有不同 local regions 的 Jack，投影距離分別為 500 與 499.9 mm
- **THEN** SHALL 接受前一配對、排除後一配對所屬候選，不以區域不同跳過

#### Scenario: 只有一側
- **WHEN** 目標在邊緣，前側沒有已勾鄰支，後側有一支
- **THEN** SHALL 只檢查後側全部配對，仍驗證目標自身所有工程規則

#### Scenario: 雙 Jack 與雙路
- **WHEN** 目標雙路每 lane 有兩個 Jack，固定普通鄰支有兩個 Jack
- **THEN** SHALL 比較 8 個對外 physical pairs，每 identity pair 一次，不建立雙路內部 500 mm 配對

#### Scenario: 無法認證數值
- **WHEN** 任一適用 pair 經既有精度提升仍不能認證 spacing verdict
- **THEN** SHALL 顯示數值評估未完成並停止，保留成果及正式 cache，不降級成無鄰支或未找到方案

### Requirement: 按目標單支分數提供最多五個不同方案

Solver Preference：系統 SHALL 按使用者所選目標 physical 支撐的既有正式單支 score 由低到高排序；雙路亦以所選 lane score 排序，不改為兩支總分或分區材料比例分數。分數相同 SHALL 依完整 normalized ordered piece signature 作穩定 tie-break。系統 SHALL 以完整 ordered pieces 去重，輸出最多 5 個合法選項；相同材料 multiset 但順序不同 SHALL 是不同排列。原布局若合法且排名符合 SHALL 允許出現，不刻意排除。

#### Scenario: 單支與整區排序不同
- **WHEN** A 的目標 score 優於 B，但 A 替換後整區材料比例較差
- **THEN** SHALL 將 A 排在 B 前，不用整區比例重排

#### Scenario: 同材料不同排列
- **WHEN** 兩方案 Steel／Jack／Shim 用量相同但 ordered pieces 不同
- **THEN** SHALL 保留為兩個方案；完全相同 signature 只列一個

#### Scenario: 雙路兩 lane 分數不同
- **WHEN** 使用者選 S2b 重算雙路，共同排列在 S2a／S2b 有不同 Gap／score
- **THEN** SHALL 按 S2b 的 score 排序，兩 lane facts 均可查看，不取平均或總分

### Requirement: 不足五個與零個必須照實呈現

系統 SHALL 顯示篩選前候選數、共同排列數（適用時）、spacing 淘汰數、唯一合法數與實際輸出數。合法選項不足五個 SHALL 全數顯示，不重複、不加入 invalid、不放寬限制。零個 SHALL 提示「本輪搜尋未找到符合條件的方案」，區分原候選不足、雙路無共同排列與鄰支 spacing 淘汰，不宣稱已證明工程無解；既有不可達預檢有證明的專屬診斷仍保留。零方案 MUST NOT 清除或覆寫舊成果。

#### Scenario: 只剩三個
- **WHEN** 100 個以內的候選篩選去重後只有三個合法方案
- **THEN** SHALL 顯示三個並說明數量，不補入重複方案或擴搜

#### Scenario: 全部被鄰支排除
- **WHEN** 原合法候選均未通過固定鄰支 spacing
- **THEN** SHALL 顯示本輪未找到及 spacing 淘汰原因，保留目標原成果或原缺失狀態、其他布局及 metadata

### Requirement: 方案必須先暫存預覽再明確套用

系統 SHALL 將五個以內的結果保留為同一對話框 session 的暫存資料，顯示材料順序、接點、Gap、全部 Jack、目標 score、更新 IDs、兩側鄰支來源與檢核範圍，並可切換方案預覽。計算完成或切換暫存方案 MUST NOT 自動提交正式成果、改主預覽、計算時間、來源、dirty 或正式 cache。只有選定一個方案並按「套用」才可提交。取消／關閉 SHALL 丟棄未套用方案，不回滾期間其他正式流程已提交的新 state；背景執行中沿既有 close policy，不新增主畫面並行編輯。

#### Scenario: 計算完成後查看五個選項
- **WHEN** 使用者切換不同候選的預覽但未按套用
- **THEN** SHALL 只更新對話框內預覽，ProjectResultModel 及主 Preview 保持原值

#### Scenario: 關閉而不套用
- **WHEN** 使用者取消或關閉已完成的候選視窗
- **THEN** SHALL 保留正式成果、時間、來源、dirty 與正式 cache，不保存未採用的其他選項

### Requirement: 套用前必須確認目前工程與鄰支快照

系統 SHALL 在 session 中記錄目標／shared inputs、分區完整幾何與 membership、正式結果容器及目標原布局、同分區勾選來源與選中鄰支布局。首次計算 SHALL 記錄該分區尚無可接續成果及預計新增的成果歸屬，MUST NOT 為取得快照而預先建立正式空成果。套用前 SHALL 依目前正式 state 重建本次選擇與比較條件，確認與搜尋快照語意一致，再驗證選中候選；輸入、shared 關係、結果歸屬、已勾集合、鄰支來源或 layout 改變時 SHALL 拒絕舊結果，提示重新執行，不自動套用另一候選。首次快照建立後，同區出現任何可接續成果，即使未勾選，也 SHALL 拒絕以舊首次候選套用，不自動改為替換新成果。首次預計使用的成果識別若被其他成果占用，SHALL 拒絕並保留目前成果，不覆寫、不於套用時靜默改用其他識別。其他分區或不相依成果變動 MUST NOT 被覆寫。過期 worker／CAD cancellation／mutation guard 拒絕時 SHALL 不採用任何正式副作用。

前置工程修改已接受且有成果清除／整體 applicability 失效 effects 時，系統 SHALL 沿用全取消與兩類 cache 全清空政策，撤銷全部 open／running Solver 快照、取消全部 running workers，不因本次目標不相依而豁免。舊單支候選／session 檢核及 staged cache updates SHALL 不可採用或補回已清空 cache。無成果 effects 的修改 SHALL 沿前置政策不取消／清空並維持模態序列化；本功能 MUST NOT 新增 scoped registry、選擇性取消或有 effects 後部分 cache 保留。

#### Scenario: 鄰支改勾另一方案
- **WHEN** 搜尋後鄰支改成另一個已勾方案，目標設定不變
- **THEN** SHALL 拒絕先前候選套用，保留目前新鄰支，不只檢查目標 ID

#### Scenario: 中間支撐重新勾選
- **WHEN** 原 A 跳過未勾 B、以 C 為鄰支，之後 B 被勾選
- **THEN** SHALL 判定鄰支快照過期並要求重算，不繼續使用 A↔C 證據

#### Scenario: 無關分區更新
- **WHEN** Z2 正常成果更新未觸發前置工程修改的全量失效，registry 仍允許採用，且 Z1 本次輸入、勾選、目標及鄰支與 baseline 一致，預計使用的成果識別仍可用
- **THEN** SHALL 以目前正式 state staging Z1 的選中新增／替換，保留 Z2 較新結果

#### Scenario: 無關分區的工程修改觸發全量失效
- **WHEN** Z2 的已接受工程修改有 committed 成果 effects，即使 Z1 目標自身 facts 未變
- **THEN** Z1 單支快照 SHALL 一併失效，拒絕舊候選 Apply／completion 及 cache 回寫，兩類 cache 全空，不以局部 baseline 相同豁免

#### Scenario: 首次候選尚未採用時同區出現成果
- **WHEN** Z1 的首次候選生成後，正式 state 加入 Z1 完整或部分成果，即使它未勾選
- **THEN** SHALL 拒絕舊首次候選套用，要求重新開啟並沿目前來源選擇規則處理；不覆寫新成果，不提交舊候選的時間、dirty 或 cache

#### Scenario: 預計新增的成果識別被占用
- **WHEN** 首次候選生成後，其他正式成果占用了本次預計新增的成果識別
- **THEN** SHALL 拒絕套用並提示重開，保留占用者與所有目前成果、時間、dirty 及正式 cache

### Requirement: 採用只替換目標並更新衍生資訊

成功套用 SHALL 在隔離 staged state 只新增／替換目標或完整 shared 兩支布局，其他支撐的 pieces、單支 verdict、來源與可見性 SHALL 原樣保留。目標已有 visibility SHALL 沿用，缺少目標成果時新布局 SHALL 預設勾選；雙路依每支既有 visibility 分別保留。成功有實際布局新增／差異的採用 SHALL 將實際更新 members 的既有 `support_plan_origins` 記為 `automatic`、更新最近計算時間與 dirty，並一次採用成果、summary 所需資料、既有保存投影及正常 Solver adoption 的 cache outcome；前置 lifecycle 的 optimization applicability SHALL 失效。完整分區可評估時 SHALL 依下一條重算完整工程摘要，MUST NOT 將本次局部檢核明細寫入保存投影。不得因新增入口而以人工修改標記自動結果。

首次套用 SHALL 在同一原子提交中新增屬於目前分區的正式成果，僅包含目標完整單位的實際布局，新布局與其成果預設可見；缺失成員 SHALL 由目前分區全體成員與實際布局之差決定。候選生成、預覽、取消、零方案、失敗及 stale completion SHALL 不建立正式空成果、不標記新計算時間或 dirty、不提交正式 cache。第一次成功新增布局 SHALL 視為 changed adoption。連續計算另一支時 SHALL 接續已建立的同區成果，不為每支重複建立一個分區容器。當既有可接續容器存在時，MUST NOT 因目標缺少成果或容器未勾選而另建首次容器。

所有受影響布局與正式 inputs 經正規化均未變時 SHALL 沿既有 no-op 政策，保留時間、來源、dirty、metadata 及正式 cache，不因重新計算而偷偷升級歷史 verdict。提交前失敗 SHALL 全部不改；提交後 UI projection 失敗 SHALL 保留完整新 state 並沿既有 projection-stale guard。材料統計與輸出 SHALL 只讀正式已勾結果，不計入未採用候選。

#### Scenario: 單支替換
- **WHEN** 使用者套用改變了 S2 布局的方案
- **THEN** SHALL 只替換 S2、標自動產生，更新必要摘要與時間／dirty；S1／S3 布局、來源與可見性維持

#### Scenario: 補回缺少的雙路
- **WHEN** S2a／S2b 成果均缺少，使用者成功套用共同候選
- **THEN** SHALL 同次新增兩支且預設勾選，不留下只補一支的中間 state，材料按兩實體計數

#### Scenario: 選回原方案
- **WHEN** 使用者套用的完整排列與 target／shared 全部目前布局相同，inputs 未變且 baseline 通過
- **THEN** SHALL 視為 no-op，不刷新正式結果或更新時間／來源／dirty，亦不保存本輪局部檢核明細

#### Scenario: 採用前或畫面更新失敗
- **WHEN** staging summary／serialization 失敗，或正式 commit 後畫面更新失敗
- **THEN** 前者 SHALL 保留全部舊 state；後者 SHALL 保留全部新 state 並啟用既有 projection guard，不部分回滾

#### Scenario: 首次套用只建立所選單位
- **WHEN** Z1 有 S1／S2／S3，尚無成果，使用者套用 S2 的合法候選
- **THEN** SHALL 原子建立一個 Z1 成果，僅有 S2 布局且預設勾選，來源為 automatic；標示缺少 S1／S3，更新時間、dirty、材料摘要與本次候選 cache，其他分區維持

#### Scenario: 首次套用雙路
- **WHEN** Z1 尚無成果，所選 S2a 與 S2b 屬同一合法雙路單位，使用者套用共同候選
- **THEN** SHALL 同次建立兩支完整布局且都預設勾選，材料按兩實體計數，不出現只有一支已提交的狀態

#### Scenario: 首次計算取消或未產生候選
- **WHEN** 尚無成果的單支 session 取消、關閉、發生錯誤、被撤銷或完成但零候選，且未成功套用
- **THEN** SHALL 保持該分區無成果，不留下空容器或虛構計算紀錄，正式 cache、dirty、時間與其他成果維持

#### Scenario: 從首次成果接續第二支
- **WHEN** 已首次套用 S2，使用者重新開啟同區 S1 的單支計算並套用
- **THEN** SHALL 在同一成果新增 S1，保留 S2 布局、來源與可見性；S2 若已勾選，SHALL 沿既有最近鄰支規則提供固定 Jack facts

### Requirement: 局部檢核不得冒充完整分區最佳解

系統 SHALL 分開呈現目標自身合法性、本次勾選鄰支檢核、完整分區工程檢核及整體最佳化結論。新增／替換後若成果容器涵蓋完整分區且 geometry 可評估，SHALL 沿原完整分區 consecutive-unit 規則重新計算衍生總分、材料比例、全部 spacing 及 verdict，不再次搜尋或重排其他布局。未勾支撐仍保留在其原成果容器中，SHALL 參與該完整容器的原規則工程摘要；即使因此完整分區 invalid，也 MUST NOT 把本次已勾局部 spacing 說成失敗或取消符合本次條件的替換。

部分成果 SHALL 沿前置 lifecycle contract 顯示缺失與完整工程評估不適用，不從剩餘 plans 自動連成完整 adjacency。首次建立的部分成果 SHALL 不填造過去的完整工程評估、分區搜尋結論、總分或最小間距；任何結構所需的內部預設值 MUST NOT 顯示成已完成的分區評估。首次成果尚無適用整體結論時 SHALL 使用「完整分區工程檢核不適用」「尚未執行分區最佳化」或等義描述，不宣稱曾完成分區最佳化再失效。單支重算 SHALL 撤銷原整組搜尋穩定／最優適用性，不因完整布局補齊或 score 重算宣稱重新完成整組最佳化。

Dialog 與套用後的成果／材料範圍資訊 SHALL 能區分首次新增、既有替換、缺少其他成員，以及完整工程檢核已完成但未執行分區最佳化。局部配對資料仍只在 Dialog session 顯示，不新增保存的局部證據或輸出欄位。

#### Scenario: 跳過未勾支撐的局部通過
- **WHEN** A 重算只對已勾 C 通過，而未勾 B 在完整成果容器中與 A 有 100 mm spacing
- **THEN** SHALL 允許該局部合格方案套用，分開顯示 A↔C 局部通過及完整分區 A↔B 違規，不隱藏差異或改寫 B

#### Scenario: 仍缺少其他支撐
- **WHEN** 補回 S2 後，分區仍缺少 S4 成果
- **THEN** SHALL 保持部分成果及完整工程檢核不適用，材料按目前已勾成果計算，不填入完整最小距離或沿用舊總分

#### Scenario: 分區只有一個完整單位
- **WHEN** 分區成員恰為所選普通支撐一支，或恰為所選完整雙路兩支，首次套用已涵蓋全區
- **THEN** SHALL 重新計算完整工程摘要，顯示實際合法性及無外部配對時的間距不適用；MUST NOT 標示缺少成果、製造零距離或宣稱分區最佳化已完成

#### Scenario: 逐支補齊仍不代表分區最佳化
- **WHEN** 使用者逐支計算並套用，最後補齊分區全部布局
- **THEN** SHALL 重算完整工程摘要而保留先前布局；整組搜尋／最優結論仍不適用，不自動執行分區搜尋

### Requirement: 局部檢核不保存且沿用既有成果保存契約

使用者決定 A：作用鄰支 IDs、全部 physical pairs／certified outcomes、minimum、no_neighbor／no_actual_jack_pairs 及篩選數量 SHALL 僅在 Dialog session 顯示，套用後或 session 結束時丟棄，MUST NOT 寫入正式 diagnostics、Project metadata、保存檔或 Excel／DXF 局部範圍標示。系統 MUST NOT 新增局部檢核 key／版本、schema／metadata、結構 validator、rename 引用契約或 migration。沒有適用 pair SHALL 在 Dialog 顯示不適用，不以零距離表示。

正式 changed adoption SHALL 只沿既有契約保存新布局、`support_plan_origins=automatic`、計算時間與前置 lifecycle 的 optimization applicability 失效，並設定既有 dirty 狀態；完整分區可評估時保留上一條產生的完整工程摘要。Save／Open／匯出 SHALL 不重新求解或執行局部 pair 檢核、不補造局部資料、不升級舊 verdict；舊檔原有布局、來源與 lifecycle 缺省 SHALL 原樣保持。尚未採用的候選 MUST NOT 被保存或重開恢復。成果詳細資訊及材料摘要 SHALL 沿既有完整／搜尋狀態呈現，不能在套用後聲稱讀得已保存的局部通過明細。

#### Scenario: 保存並重新開啟
- **WHEN** 單支新布局已採用，使用者儲存並開啟 Project
- **THEN** SHALL 保留選中布局、automatic 來源、時間、既有分區 applicability 與適用的完整工程摘要；MUST NOT 保留或恢復局部鄰支／pairs／minimum，也不重跑求解或局部檢核

#### Scenario: 不恢復未採用候選
- **WHEN** 本輪顯示五個方案，使用者套用其中一個後保存並重開
- **THEN** SHALL 只有正式選中布局，其他四個暫存候選及本輪局部檢核報告 SHALL 不在 payload 中，亦不重開恢復

#### Scenario: 歷史檔沒有局部證據
- **WHEN** 開啟相容舊成果
- **THEN** SHALL 原樣保留既有值與缺省，不猜鄰支勾選範圍，不新增局部 metadata 或本功能已驗證標記，Save 亦不補造

#### Scenario: 匯出與未採用候選
- **WHEN** 使用者匯出已套用的單支布局
- **THEN** SHALL 沿既有格式及完整工程／lifecycle 投影輸出，材料只計正式已勾布局，不新增 Excel／DXF 局部欄位或文字標示、不執行局部檢核，未採用候選與其他輸出邊界不受影響

### Requirement: 首次成果須以既有格式保存並可接續

Workflow／Compatibility Rule：首次成功採用的普通或雙路布局 SHALL 沿既有 Project schema、逐支來源與 lifecycle 格式保存，不新增 schema version、migration、局部檢核 metadata 或虛構整區搜尋 diagnostics。保存／重開 SHALL 保留實際布局、勾選狀態、來源、計算時間及缺失／判定適用性；後續同區單支操作 SHALL 辨識並接續這份成果。重開、預覽及 Excel／DXF 匯出 MUST NOT 自動重新求解或執行局部間距檢核，不恢復未採用候選，不把部分成果升級成完整合法解。既有舊成果與歷史缺省語意 SHALL 保持相容，不藉開啟或保存回填新標記。

#### Scenario: 首次部分成果保存並重開
- **WHEN** Z1 有 S1／S2／S3，但使用者只套用 S2 後保存及重開
- **THEN** SHALL 只恢復 S2 正式布局及其 automatic 來源、可見性與原計算時間，仍標示缺少 S1／S3；下一次計算 S1 時可接續這份成果，不要求先做分區求解

#### Scenario: 首次成果匯出
- **WHEN** 使用者匯出首次採用的部分成果
- **THEN** SHALL 沿既有格式與匯出條件輸出正式已勾布局及材料，保留既有範圍／適用性語意，不增加局部報告欄位、不補出未計算支撐或未採用候選

#### Scenario: 首次完整單位保存並重開
- **WHEN** 分區只有所選完整普通或雙路單位，首次套用後保存及重開
- **THEN** SHALL 保留完整工程檢核摘要與單支自動來源，分區最佳化結論仍不適用，不重跑搜尋或局部檢核
