# 首次單支計算與既有重算的規格變更

## 閱讀導航

- **P0 現在必讀（3 項）**：修改後「只重算指定支撐或完整雙路單位」、新增「首次成果須以既有格式保存並可接續」、修改後「局部檢核不得冒充完整分區最佳解」。
- **P1 實作前閱讀**：修改後的快照與採用要求；[design.md](../../design.md) D1～D4；[tasks.md](../../tasks.md) 各驗證條件。
- **P2 需要時再讀**：[主規格](../../../../../specs/single-support-reoptimization/spec.md) 的候選生成、五百毫米門檻、排序與局部明細不保存要求均沿用，可先跳過其未變更的細節及 Waler／DXF 辨識規格。

## MODIFIED Requirements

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

## ADDED Requirements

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
