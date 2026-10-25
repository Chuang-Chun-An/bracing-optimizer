# single-support-reoptimization Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「只重算指定支撐或完整雙路單位」、「先保留一百候選再檢查已勾鄰支」，確認此功能的主要行為。
- **P1 實作前閱讀**：修改鄰支顯示時讀「鄰支前後側須依由左至右的閱讀方向顯示」「顯示方向不得改變鄰接與計算結果」「鄰支摘要與檢核明細須使用同一顯示映射」；其他修改依範圍讀取對應 Requirement。成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義已指定分區的支撐，如何在尚無成果時首次計算，或在已有成果時以其他已勾布局作為固定鄰支條件重算一支或完整雙路單位，提供最多五個可比較方案。只有明確套用才新增／替換正式布局，後續可逐支接續；包含候選篩選、分數排序、Dialog 局部檢核及部分成果生命週期。局部明細不持久化，逐支補齊不等於完成分區最佳化。

## Requirements

### Requirement: 只重算指定支撐或完整雙路單位

主畫面工程配置支撐工具列 SHALL 保留「單支支撐配置」「分區支撐配置」的單支在左排列與頁面可見性。使用者須選目前非空分區的目標，不要求先有成果或勾選；雙路須明示並搜尋完整兩支，不把 partner 當外部鄰支。保留既有全案基本／求解準備 gate、分區完整幾何及局部候選搜尋限制。未分區、目標不存在或共同契約不成立須拒絕，不隱式修復。歷史是逐構件保存，入口 SHALL 依目前唯一勾選方案取得固定鄰支，不再要求挑一個要覆寫的分區容器；目標舊案未勾仍可新算。格式無法可靠解析者不假裝無成果。

#### Scenario: 同區有多次計算歷史
- **WHEN** Z1 各構件保存多案，使用者選 S1 單支計算
- **THEN** SHALL 沿目前勾選取得鄰支，不要求選「替換哪個容器」，其他歷史不變

#### Scenario: 首次與雙路
- **WHEN** 無任何成果且目標為合法雙路
- **THEN** SHALL 允許候選計算，只有套用時同次新增兩 lane；取消不留下空批次

#### Scenario: 工程配置支撐有並列的兩個入口
- **WHEN** 使用者切換到主畫面「工程配置 → 支撐」
- **THEN** SHALL 由左至右顯示「單支支撐配置」「分區支撐配置」，各開原對應流程，不在結果頁另放該工程配置入口。

#### Scenario: 入口隨工程配置支撐介面切換
- **WHEN** 使用者切換至工程配置的圍令／斜撐、材料設定或分析結果
- **THEN** SHALL 隱藏工程配置的單支支撐入口，圍令／其他頁原工具維持；結果頁勾選仍是固定鄰支來源。

#### Scenario: 同一分區有多個成果容器
- **WHEN** 目標目前同一分區可接續的正式成果容器有兩個或以上
- **THEN** SHALL 改依目前逐構件唯一勾選解析，不要求選要覆寫的容器；該區所有歷史保留，尚未 Apply 不新增方案。

#### Scenario: 修改後目標缺少成果
- **WHEN** 目標目前沒有方案或沒有勾選，使用者指定它計算
- **THEN** SHALL 允許依目前 S2 條件生成候選，不要求原先有 S2 方案；保留 S1／S3 歷史及勾選。

#### Scenario: 目標未勾選
- **WHEN** 目標 S2 有成果但未勾選，使用者指定它重算
- **THEN** SHALL 仍搜尋指定目標，成功 Apply 新案直接勾選，舊案保留。

#### Scenario: 選到雙路其中一支
- **WHEN** S2a／S2b 為合法雙路，使用者選 S2a
- **THEN** SHALL 明示兩支 IDs、同次生成共同排列候選並逐 lane 算 Gap／issues，partner 不當外部鄰支；Apply 才同次新增兩案。

#### Scenario: 沒有可接續的分區成果
- **WHEN** 目標已有非空分區、通過既有驗證，但該分區沒有完整或部分成果容器
- **THEN** SHALL 允許首次單支計算，不要求先分區求解；開啟／計算不建空正式批次。

#### Scenario: DXF 匯入後首次單支計算
- **WHEN** DXF 已完成 Review 並匯入，使用者已指定目標的非空分區，資料通過既有驗證，該區沒有任何完整／部分成果
- **THEN** SHALL 允許首次計算且兩側無已勾成果時局部間距不適用；仍檢查目標全部必要條件，不呼叫分區搜尋。

#### Scenario: 其他分區已有成果
- **WHEN** Z2 已有成果，但選定 Z1 沒有可接續成果且驗證通過
- **THEN** SHALL 允許 Z1 首次單支計算，Z2 所有方案、勾選、來源及較新成果保持。

#### Scenario: 單支計算準備尚未就緒
- **WHEN** 選擇目標後，該次單支操作因未指定分區、材料或幾何等求解準備條件被阻擋
- **THEN** SHALL 沿既有準備 gate 回報原因，不啟動搜尋、建立方案或隱式分區。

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

session SHALL 固定目標／shared 工程輸入、完整分區幾何與 membership、當前勾選及局部鄰支來源／排列。套用前 SHALL 重建比較，驗證 registry、mutation guard 與語意 baseline；輸入／關係／有效選用或鄰支變動須拒絕，不自換候選。新 plan／batch identity 衝突須拒絕，不覆寫占用者。無關結果的新增若不改本次語意 SHALL 合併保留；歷史尚無容器或同區多容器不再作採用依據。工程修改使保存驗證過時仍沿全量 stale／取消／cache guard，不以保留歷史允許舊候選回寫。

#### Scenario: 鄰支改勾
- **WHEN** 候選生成後最近已勾鄰支換案，或原未勾中間 B 被勾
- **THEN** SHALL 拒絕舊候選，保持目前新選用與歷史，不提交舊 cache

#### Scenario: 無關歷史新增
- **WHEN** 其他分區新增歷史但本次工程／選用 baseline 未變且 registry 仍可採用
- **THEN** SHALL 可追加本次目標批次並保留其他較新成果，不再以舊容器快照覆寫

#### Scenario: 鄰支改勾另一方案
- **WHEN** 搜尋後鄰支改成另一個已勾方案，目標設定不變
- **THEN** SHALL 拒絕原候選 Apply、保留目前鄰支與勾選，不只比較目標 ID、不回寫舊 cache。

#### Scenario: 中間支撐重新勾選
- **WHEN** 原 A 跳過未勾 B、以 C 為鄰支，之後 B 被勾選
- **THEN** SHALL 判定局部鄰支 baseline 過時、要求重新計算，保留目前 B，不沿用原 A–C 篩選證據。

#### Scenario: 無關分區更新
- **WHEN** Z2 正常成果更新未觸發前置工程修改的全量失效，registry 仍允許採用，且 Z1 本次輸入、勾選、目標及鄰支與 baseline 一致，預計使用的成果識別仍可用
- **THEN** SHALL 在 registry 與本次 baseline 仍有效時新增本批，合併保留 Z2 較新成果，不以舊容器副本回滾。

#### Scenario: 無關分區的工程修改觸發全量失效
- **WHEN** Z2 的已接受工程修改有 committed 成果 effects，即使 Z1 目標自身 facts 未變
- **THEN** SHALL 作廢 Z1 snapshot 並拒絕 Apply／completion／cache 回寫，不以局部 baseline 相同豁免全取消。

#### Scenario: 首次候選尚未採用時同區出現成果
- **WHEN** Z1 的首次候選生成後，正式 state 加入 Z1 完整或部分成果，即使它未勾選
- **THEN** SHALL 若當前選用／工程／鄰支 baseline 改變則拒絕；只有未勾歷史新增且語意不變時可追加本次，不覆寫該新歷史。

#### Scenario: 預計新增的成果識別被占用
- **WHEN** 首次候選生成後，其他正式成果占用了本次預計新增的成果識別
- **THEN** SHALL 拒絕 Apply，保留占用者與全部現況，不覆寫或靜默改成既存 ID。

### Requirement: 採用只替換目標並更新衍生資訊

成功套用 SHALL 新增僅涵蓋目標或完整 shared 兩 lane 的方案及批次，直接勾選新案並取消同構件舊勾選，保留全部舊歷史；其他構件排列、選用及來源不變。成功新事件即使排列相同仍是新計算紀錄；重送同一採用事件必須冪等。新案來源為 automatic，更新實際計算時間／dirty 及正常 cache outcome。提交後 SHALL 啟動統一結果驗證；驗證未通過不撤銷新案。提交前失敗全不變，UI refresh 失敗保留完整新 state。材料及輸出只讀目前勾選者，不含其餘候選。

#### Scenario: 原目標隱藏
- **WHEN** S2 舊方案未勾，使用者套用新單支方案
- **THEN** 新案 SHALL 直接勾選，不沿用舊 hidden；舊案保留，S1／S3 不變

#### Scenario: 套用相同排列的另次計算
- **WHEN** 有效的新計算事件套用與原方案相同的完整排列
- **THEN** SHALL 新增歷史及批次並選用，不把這次計算套用當成人工 no-op

#### Scenario: 單支替換
- **WHEN** 使用者套用改變了 S2 布局的方案
- **THEN** SHALL 只新增 S2 新方案與批次並直接勾選，S2 舊案保留、S1／S3 不變，隨後統一驗證。

#### Scenario: 補回缺少的雙路
- **WHEN** S2a／S2b 成果均缺少，使用者成功套用共同候選
- **THEN** SHALL 同次新增／勾選兩 lane、逐實體計材料，不留下半組採用；其他歷史保留。

#### Scenario: 選回原方案
- **WHEN** 使用者套用的完整排列與 target／shared 全部目前布局相同，inputs 未變且 baseline 通過
- **THEN** SHALL 另一個成功計算事件即使排列相同仍新增方案／批次；單純勾回既存案則不新增，只標組合待驗證。

#### Scenario: 採用前或畫面更新失敗
- **WHEN** staging summary／serialization 失敗，或正式 commit 後畫面更新失敗
- **THEN** SHALL staging 失敗全不變；commit 後畫面失敗保持完整新案／選用／dirty 並啟用 projection guard，不部分回滾。

#### Scenario: 首次套用只建立所選單位
- **WHEN** Z1 有 S1／S2／S3，尚無成果，使用者套用 S2 的合法候選
- **THEN** SHALL 只新增 S2 及一個成功批次並勾選，S1／S3 未完成，沒有虛構完整區結果。

#### Scenario: 首次套用雙路
- **WHEN** Z1 尚無成果，所選 S2a 與 S2b 屬同一合法雙路單位，使用者套用共同候選
- **THEN** SHALL 同次新增／勾選完整兩 lane，automatic 來源及材料分別保存，不留半組中間 state。

#### Scenario: 首次計算取消或未產生候選
- **WHEN** 尚無成果的單支 session 取消、關閉、發生錯誤、被撤銷或完成但零候選，且未成功套用
- **THEN** SHALL 不建立空方案／batch，不更新正式時間、dirty 或 cache。

#### Scenario: 從首次成果接續第二支
- **WHEN** 已首次套用 S2，使用者重新開啟同區 S1 的單支計算並套用
- **THEN** SHALL 為 S1 新增另一批次／方案並直接勾選，保留 S2 所有歷史及勾選；後續局部鄰支仍按當前選用。

### Requirement: 局部檢核不得冒充完整分區最佳解

Dialog 局部候選篩選仍依既有已勾最近鄰支規則。加入結果後的正式組合驗證 SHALL 改依目前完整工程幾何及已勾方案，不依舊容器內全部 hidden plans。缺少 B 時標未完成，不採用 Dialog 可能使用的 A–C 局部篩選證據作全區判定。逐支補齊可在統一驗證後通過工程檢查，不宣稱重新完成分區最佳化，也不重新排列。

#### Scenario: 局部與正式範圍不同
- **WHEN** A 單支候選曾跳過未勾 B 比較 C，採用後 B 仍未勾
- **THEN** 正式結果 SHALL 顯示 B 未完成，不比較 A–C、不讀 hidden B 補成完整組合；Dialog 局部通過不等於全區通過

#### Scenario: 跳過未勾支撐的局部通過
- **WHEN** A 重算只對已勾 C 通過，而未勾 B 在完整成果容器中與 A 有 100 mm spacing
- **THEN** SHALL 允許符合當輪有效局部條件的候選套用；正式驗證標 B 未完成、不讀 hidden B、不建立 A–C 全區比較。

#### Scenario: 仍缺少其他支撐
- **WHEN** 補回 S2 後，分區仍缺少 S4 成果
- **THEN** SHALL 明列 S4 未完成；其他方案與材料保留，不給完整全區通過、總最小距離或補造 S4。

#### Scenario: 分區只有一個完整單位
- **WHEN** 分區成員恰為所選普通支撐一支，或恰為所選完整雙路兩支，首次套用已涵蓋全區
- **THEN** SHALL 統一驗證可完成該單位；無外部 pair 顯示不適用而非 0，不宣稱已執行分區最佳化。

#### Scenario: 逐支補齊仍不代表分區最佳化
- **WHEN** 使用者逐支計算並套用，最後補齊分區全部布局
- **THEN** SHALL 以統一驗證更新工程判定並保留各排列，不重跑分區搜尋或宣稱全域最優。

### Requirement: 局部檢核不保存且沿用既有成果保存契約

候選 session 的作用鄰支清單、篩選計數及局部 pair 明細 SHALL 仍在 session 結束丟棄，不當作正式全區證據。正式新增方案、批次、唯一選用及統一驗證的最新判定 SHALL 依本次 result-history-selection／result-validation／project-schema-compatibility 保存；本次必要歷史 metadata 及格式版本明確取代原禁止新增欄位的限制。不保存未選候選、不從舊 session 猜補全區已驗證。

#### Scenario: 加入後保存
- **WHEN** S2 套用並觸發統一驗證後保存
- **THEN** SHALL 保存選中排列、批次、選用及最新正式驗證，不保存其餘候選與當輪局部篩選報告

#### Scenario: 保存並重新開啟
- **WHEN** 單支新布局已採用，使用者儲存並開啟 Project
- **THEN** SHALL 恢復已選排列、批次、選用及最新正式驗證，不保存本輪 session 的局部篩選報告，也不重新求解。

#### Scenario: 不恢復未採用候選
- **WHEN** 本輪顯示五個方案，使用者套用其中一個後保存並重開
- **THEN** SHALL 只保留此次所選案與過去正式歷史，其他四個暫存候選及其篩選報告不進 payload。

#### Scenario: 歷史檔沒有局部證據
- **WHEN** 開啟相容舊成果
- **THEN** SHALL 保留可解析方案並標目前驗證待更新，不猜造 Dialog 鄰支／配對或局部 marker。

#### Scenario: 匯出與未採用候選
- **WHEN** 使用者匯出已套用的單支布局
- **THEN** SHALL 只輸出正式已勾方案及最新正式狀態，不寫檔保存新歷史、不重驗，不包含其他暫存候選。

### Requirement: 首次成果須以既有格式保存並可接續

首次支撐採用 SHALL 走本次統一歷史格式，不再要求接續同一個分區成果容器。首案只保存實際目標／shared 單位，其他成員列未完成。後續單支加入各新增批次及方案，沿目前選用與同一工程分區繼續；Save／Open 恢復全部歷史與目前選用，不補未算成員、不重跑 Solver。

#### Scenario: 首次後接續另一支
- **WHEN** 先套用 S2，再套用 S1，保存並重開
- **THEN** SHALL 有兩個成功計算批次，各支選中自己的最新案，其餘未算者仍未完成

#### Scenario: 首次部分成果保存並重開
- **WHEN** Z1 有 S1／S2／S3，但使用者只套用 S2 後保存及重開
- **THEN** SHALL 只恢復已加入的 S2、automatic 來源、選用、批次與真實時間，S1／S3 未完成；下次可另批新增 S1。

#### Scenario: 首次成果匯出
- **WHEN** 使用者匯出首次採用的部分成果
- **THEN** SHALL 允許輸出實際勾選的部分排列及未完成狀態，不補未算構件或未選候選，不隱式驗證／保存 Project。

#### Scenario: 首次完整單位保存並重開
- **WHEN** 分區只有所選完整普通或雙路單位，首次套用後保存及重開
- **THEN** SHALL 恢復完整現存方案與其最新有效證明，無有效證明則 pending，不製造缺失、不宣稱分區最佳化，也不重驗。

### Requirement: 鄰支前後側須依由左至右的閱讀方向顯示

單支支撐首次計算及重算 SHALL 依同分區既有共同橫向軸，選擇朝工程世界座標 X 增加的方向作為正向閱讀方向；該方向的排序較小側 SHALL 顯示「前側」、較大側 SHALL 顯示「後側」。若橫向軸沒有可辨識的 X 分量，SHALL 取 Y 增加方向，即由下往上。此方向 SHALL 不依支撐編號、表格順序、起終點選取方向、視窗位置、縮放或預覽旋轉決定。

精確方向選擇沿既有方向零值容差 ε = 1e-9（無單位）：對既有單位橫向量 r，r.x > ε 時取 r；r.x < -ε 時取 -r；|r.x| <= ε（含等號）時取 Y 分量為正的一向。此容差僅定義顯示方向，不是距離、間距或幾何合法性的容差。斜向支撐 SHALL 沿完整橫向軸閱讀，不直接依中點 X 單欄重新排序。

#### Scenario: Y1A 最左支撐 S1
- **WHEN** Y1A 幾何中 S1 中點為 (341788, -714196)、S2 為 (351288, -714196)，兩支垂直且同區，S2 有唯一已勾成果，S1 左方無其他支撐
- **THEN** S1 SHALL 顯示「前側：無鄰支／不適用」「後側：S2」，S2 的來源識別及實際比較數值維持

#### Scenario: Y1A 中間支撐 S2
- **WHEN** Y1A 的 S1、S2、S3 由左往右排列，兩側最近的 S1、S3 都有唯一已勾成果
- **THEN** S2 SHALL 顯示前側 S1、後側 S3，不依內部排序為 S3、S2、S1 而反轉使用者標示

#### Scenario: 斜向分區
- **WHEN** 共同橫向軸具有非零 X、Y 分量，工程幾何通過既有驗證
- **THEN** SHALL 沿同一軸取朝 X 增加的一向顯示前後側，保留縱向錯開支撐的原工程鄰接，不改用 X 單欄建立新相鄰集合

#### Scenario: 水平支撐及零值邊界
- **WHEN** 共同橫向軸滿足 |r.x| <= ε，包括等號
- **THEN** SHALL 以 Y 增加為正向閱讀；水平支撐下方顯示為前側、上方為後側，不改工程零值判斷或允許誤差

#### Scenario: 改表格順序或全組反轉端點
- **WHEN** 同一幾何重排 Project rows、改支撐 ID，或所有支撐同時交換起終點但仍通過既有工程檢查
- **THEN** 同一實體位置的前後側 SHALL 保持一致；原來混向而不合法的資料仍須被原 gate 拒絕

### Requirement: 顯示方向不得改變鄰接與計算結果

前後側顯示轉換 SHALL 只改單支視窗的標示與閱讀順序，不改既有完整分區方向、單位代表位置、橫向排序、最近已勾鄰支選擇、單側缺失、來源衝突處理、雙路外部實體範圍、比較配對 first／second、間距判定、候選數量、分數及輸出排序。固定同一工程輸入、勾選、候選池及搜尋政策時，轉換前後 SHALL 具有相同候選 ordered pieces、淘汰計數、配對證據、最小間距及 verdict；正式 cache 與採用 baseline SHALL 不因開啟／查看新的顯示而變動。完整分區求解與正式組合驗證 SHALL 保持既有方向與流程。

#### Scenario: 中間支撐沒有勾選方案
- **WHEN** 左到右為 A、B、C，計算 A，B 未勾而 C 已勾
- **THEN** A 的後側 SHALL 顯示 C，仍依既有單支規則跳過 B；完整分區驗證仍使用原 A–B、B–C，不新增 A–C 全區比較

#### Scenario: 雙路與零 Jack 鄰支
- **WHEN** 原最近鄰支為合法雙路且只一 lane 已勾，或為已勾但可解析的零 Jack 布局
- **THEN** SHALL 只轉換該鄰支的顯示側別，維持已勾實體範圍與無實際配對語意，不補 lane、不越過零 Jack 鄰支、不產生額外比較

#### Scenario: 相同輸入比較顯示轉換前後
- **WHEN** 同一固定輸入及候選池分別套用原內部標示與新的顯示映射
- **THEN** 候選排列、分數、各淘汰數、完整配對證據與最小距離 SHALL 相同，僅前後側畫面文字及區塊閱讀順序不同

### Requirement: 鄰支摘要與檢核明細須使用同一顯示映射

單支支撐視窗上方的鄰支名稱／來源摘要、每案局部檢核的側別標題及無鄰支訊息 SHALL 使用同一份本輪顯示方向，先顯示前側、再顯示後側。重新切換候選、預覽重繪及重新計算 SHALL 不留下舊側別。配對證據中每個支撐 ID、材料位置、來源及數值 SHALL 保持與原實體一致，不為符合畫面閱讀順序交換其 first／second 欄位。

映射 SHALL 為 session-only，不新增使用者方向設定或保存欄位；開啟／關閉視窗、查看與切換候選 SHALL 不修改成果、勾選、計算時間、dirty 或正式 cache。工程／勾選變動仍依既有快照守衛作廢本輪，不藉映射重新解讀舊候選。

#### Scenario: Y1A 摘要與明細一致
- **WHEN** S1 的右側 S2 是本輪固定鄰支，使用者依序查看第一案、第二案並調整視窗大小
- **THEN** 上方與各案明細 SHALL 都把 S2 顯示在後側、無鄰支顯示在前側，來源及配對支撐 ID 仍正確，正式成果不變

#### Scenario: 改勾鄰支後舊視窗失效
- **WHEN** 新顯示方向的候選建立後，最近鄰支的正式勾選改變或工程更新使快照失效
- **THEN** SHALL 沿原守衛拒絕舊候選採用，不利用新映射替換鄰支、恢復候選或繞過 cache／baseline 保護
