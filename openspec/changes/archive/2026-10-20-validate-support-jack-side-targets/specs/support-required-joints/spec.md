# 支撐斷點設定方向一致性 delta

## 閱讀導航

- **P0 現在必讀**：「斷點側別與目標區域不得方向矛盾」及「設定方向衝突必須在自動候選使用前阻擋」。
- **P1 實作前閱讀**：「設定方向檢查不得改判人工或歷史布局」；共用驗證與錯誤定位讀 [另一份 delta](../main-project-validation/spec.md)。
- **P2 需要時再讀**：主規格「Jack 側別只限制斷點所在分區」「雙路支撐必須同時滿足兩支設定」「算術不可達的必要位置必須警告並停止自動求解」。搜尋容量、評分與輸出章節可先跳過。

## ADDED Requirements

### Requirement: 斷點側別與目標區域不得方向矛盾

系統 SHALL 將已套用斷點側別與自動 Jack 目標區域的方向矛盾視為**輸入設定一致性錯誤**。它 SHALL 與實際布局的 Engineering Hard Constraint 分開；TargetJackRegions SHALL 繼續是自動配置條件，不因本規則成為人工布局的工程硬限制。本規則 SHALL 採使用者決定 B：每槽至少一個存在目標符合指定側，不要求目標與斷點同區。

令啟用斷點位置為 r，C 為該支正式有效 local 柱位置序列，斷點區域 c = 1 + count(p ∈ C, p ≤ r)，E 為完整目標 multiset 中所有存在的目標（保留原順序與重複）。對每個 inside／outside 槽，SHALL 依下表採「至少一個存在目標符合」判斷；槽內存在目標為 OR、三槽之間仍為 AND，各槽獨立且可由不同目標滿足，MUST NOT 要求每個目標皆符合每個槽位。單 Jack 行為 SHALL 與原方向規則相同。

| 側別 | 設定方向衝突 | 方向檢查允許 |
|---|---|---|
| inside／以內 | E 非空且全部 t > c | E 非空且至少一個 t ≤ c |
| outside／以外 | E 非空且全部 t < c | E 非空且至少一個 t ≥ c |
| any／不限 | 無 | 不新增限制 |

E 為空時 SHALL 不產生方向錯誤，沿原「目標不存在」求解準備提示與自動求解拒絕；MUST NOT 用不存在的目標作為方向符合的證據。每個失敗槽 SHALL 只產生一筆 conflict facts，包含該槽身份、r、side、c 及全部存在目標與其區域，保留重複；MUST NOT 逐目標項次報錯或只列出其中一個目標。

空槽 SHALL 不新增方向條件。t=c SHALL 只表示方向檢查通過，後續同區 Jack 全構件端點、材料可達性、禁區及其他布局規則 SHALL 繼續成立；MUST NOT 因同區或方向相符宣稱有解。r 恰在柱位時 SHALL 依既有公式歸入該柱後方區域，不改容差或任意歸前區。

普通支撐 SHALL 使用 own rounded local 柱位；合法雙路支撐 SHALL 使用與正式求解相同的有效柱位聯集及既有去重規則，分別檢查兩 lane 自己三槽／側別。MUST NOT 用 Zoning、其他普通支撐柱位、代表 lane 的斷點或世界投影分區代替。

不存在的目標區域 SHALL 不被當成本規則的方向衝突，仍由原有求解準備／自動目標可達性檢查處理；一份目標列表同時有存在與不存在的區域時，SHALL 仍檢查其中存在的項目。來源非法或缺失時 SHALL 保留原格式／範圍／群組錯誤，不假設空柱位、刪槽、補值或猜測方向；來源合法的空柱清單 SHALL 仍表示只有第 1 區。

#### Scenario: 截圖案例在資料階段拒絕

- **WHEN** S5 長度 21300 mm、有效柱位為 7700／13600 mm，斷點槽 1 為 5000／inside，目標為 `[2]`
- **THEN** SHALL 回報斷點第 1 區要求以內卻指定後方第 2 區的設定錯誤，不以「不同區不適用」放行自動計算

#### Scenario: 以外卻指定前方區域

- **WHEN** 斷點在第 2 區、side=outside，目標為 `[1]`
- **THEN** SHALL 判為方向衝突，不以實際布局側別不適用替代設定審查

#### Scenario: 已在指定側的其他區域允許

- **WHEN** 斷點第 2 區／inside、目標 `[1]`，或斷點第 1 區／outside、目標 `[2]`
- **THEN** 本方向檢查 SHALL 通過，不新增「必須有同區 Jack」或「必須貼齊斷點」要求

#### Scenario: 雙 Jack 至少一個存在目標符合即通過

- **WHEN** 斷點在第 2 區且為 inside，雙 Jack 目標是 `[1,3]`，且這些區域皆存在
- **THEN** 本槽方向檢查 SHALL 通過，因第 1 區符合 t≤c，MUST NOT 因第 3 區在後方判為方向衝突；後續同區精確側別、算術及禁區仍 SHALL 檢查，通過本槽不代表有解

#### Scenario: 雙 Jack 全部存在目標反向才失敗

- **WHEN** 斷點槽 1 在第 1 區、r=2000 mm、side=inside，雙 Jack 目標 `[2,2]` 皆存在
- **THEN** SHALL 只回報該槽一筆方向錯誤，facts 保留兩個第 2 區目標，訊息 SHALL 列出「斷點 1（2000 mm，第 1 區）設定以內，但目標第 2、2 區皆位於斷點後方」，MUST NOT 逐目標項次產生兩筆錯誤或去重成一個目標

#### Scenario: 三槽條件同時成立

- **WHEN** 槽 1 為第 1 區的 outside，槽 3 為第 2 區的 inside，目標 `[2]`，而槽 2 空白
- **THEN** 本方向檢查 SHALL 通過，槽 3 仍須接受後續同區精確側別檢查，三槽原位置／配對保持不變

#### Scenario: 不同槽位可由不同目標滿足

- **WHEN** 雙 Jack 目標 `[1,3]` 皆存在，第 2 區的一個槽設 inside、另一個槽設 outside，第三槽空白
- **THEN** 兩個啟用槽的方向檢查 SHALL 分別由第 1 區及第 3 區目標滿足，且槽間 AND 通過；MUST NOT 要求同一目標滿足全部槽或因空槽新增限制

#### Scenario: 同區與柱位等號

- **WHEN** C=`[7700,13600]` 且 r=7700、side=inside、目標 `[2]`
- **THEN** SHALL 以 c=2 判為本方向檢查通過；既有柱禁區仍可獨立阻擋，不藉此改成允許柱位接點

#### Scenario: 不存在的目標不升級基本錯誤

- **WHEN** 只有第 1～2 區，斷點第 1 區／inside，目標 `[3]`
- **THEN** E 為空，本方向檢查 SHALL 不新增方向衝突，既有求解準備 SHALL 提示第 3 區不存在，且自動求解 SHALL 仍拒絕

#### Scenario: 不存在項目不掩蓋已存在項目的衝突

- **WHEN** 只有第 1～2 區，斷點第 1 區／inside，雙 Jack 目標 `[2,3]`
- **THEN** 第 3 區不存在 SHALL 不計入 E，E 只含第 2 區且全部反向，故 SHALL 為該槽回報一筆方向錯誤、facts 只列存在的第 2 區；不因第 3 區不存在跳過整份方向審查，也不讓第 3 區滿足方向條件

#### Scenario: 雙路使用有效聯集且保留 lane 歸屬

- **WHEN** 合法 shared 兩 lane 的有效柱位合併後為 `[4000,8000]`，共同目標 `[2]`；A 槽 1 為 6000／inside，B 槽 3 為 3000／inside
- **THEN** 本例共同目標只有 `[2]`，新規則下結果 SHALL 維持 A 通過、B 槽 3 只回報一筆方向衝突且列出完整存在目標 `[2]`；A 即使原始 own 柱位缺少 4000 也 MUST NOT 被錯判為第 1 區；聯集及任何槽位 SHALL 不回寫輸入

#### Scenario: 雙路雙 Jack 仍逐 lane 逐槽判定

- **WHEN** 合法 shared 兩 lane 的有效柱位合併為 `[4000,8000]`，共同目標 `[1,3]`；A 槽 1 為 6000／inside，B 槽 3 為 6000／outside
- **THEN** A 槽 1 SHALL 因第 1 區符合而通過、B 槽 3 SHALL 因第 3 區符合而通過；MUST NOT 將不同 lane 的側別扁平化，方向通過後仍 SHALL 驗證兩 lane 的完整共同布局

### Requirement: 設定方向衝突必須在自動候選使用前阻擋

整體分區與單支支撐自動計算 SHALL 使用同一設定方向規則，在目標候選 cache lookup／候選生成／Phase 2 前檢查；MUST NOT 只依賴 GUI 基本驗證或在最終 Top N 事後過濾。直接呼叫自動 use case 時 SHALL 同樣拒絕方向矛盾的目標設定。單支預檢 SHALL 檢查目標單位的所有 lane，MUST NOT 對固定鄰支新增自動目標 gate；Project 入口的既有全案基本驗證範圍另依共用驗證規格。

衝突 SHALL 回報設定問題及對應槽位／區域事實，不描述成已進行有限搜尋但找不到候選，也不混稱為算術不可達。系統 SHALL 保留原成果、正式快取及其他 committed state，不採用部分結果、不自動移位／換側／換目標。基本資料檢查 SHALL 不執行材料可達搜尋；原有算術及禁區預檢仍在自動計算階段處理。

#### Scenario: warm cache 不能繞過

- **WHEN** 整體或單支自動 use case 收到方向矛盾設定，且記憶體已有候選快取
- **THEN** SHALL 在讀取候選池前停止，不呼叫候選生成或 Phase 2，原快取與成果保持不變

#### Scenario: 只在 partner 有衝突

- **WHEN** 單支重算選到 shared 的 A，但衝突出現在 B 的 own 斷點
- **THEN** SHALL 拒絕目標雙路單位並指出 B，不只檢查使用者選到的 lane

### Requirement: 設定方向檢查不得改判人工或歷史布局

純實際布局工程評估 SHALL 維持原有精確接點及同區側別規則：只有 Jack actual region 等於斷點區域時，才檢查 inside 的 end≤r 或 outside 的 start≥r；其他區域仍為 not_applicable，MUST NOT 因 target 不符新增布局 issue 或 score 懲罰。這不豁免既有人工入口的全案基本驗證；正式輸入方向矛盾時，既有入口 SHALL 要求先修正設定，而非改判已保存布局。

格式及範圍合法的方向矛盾設定 SHALL 仍可依既有流程保存、載入與修正，不新增 schema／migration 或檔案拒絕規則。檢查 SHALL 不修改歷史 pieces、placements、verdict、score 或來源。

#### Scenario: 舊檔保留後提示修正

- **WHEN** 載入格式合法、包含 S5 的 5000／inside 與目標 `[2]` 的舊 Project
- **THEN** SHALL 保留輸入與原成果；之後執行基本驗證 SHALL 回報新設定錯誤，不在載入時修補輸入或重算歷史 verdict

#### Scenario: 既有跨區人工評估保持

- **WHEN** 純布局評估收到第 2 區斷點／outside、實際 Jack 在第 1 區的相同 pieces 與原合法結構設定
- **THEN** 該實際 Jack 的側別 SHALL 仍為不適用，MUST NOT 因本次新增輸入一致性規則產生新的工程 issue；Project 人工入口的基本驗證另行適用
