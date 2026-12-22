# 端板交點證據 exact reuse 增量規格

## 閱讀導航

| 優先 | Requirement／文件 | 閱讀目的 |
|---|---|---|
| P0 現在必讀（3 項） | R1、R2、R3 | Exact-equivalent input、root lifecycle 與輸出透明性 |
| P1 實作前閱讀 | R4、R5；[design](../../design.md) D2–D6 | Provenance、保守 fallback、return／exception 契約 |
| P2 需要時再讀 | R6、R7；design D7–D8 | Benchmark 欄位與停止條件 |
| 可先跳過 | 原主規格的工程 scenarios 可在 regression 時核對 | 本 delta 不修改原有四個 Requirements、工程門檻或 ownership 規則 |

R1–R7 是以下七個 Requirement 的閱讀編號，均屬 Implementation Detail；不新增 Engineering Hard Constraint、Solver Preference 或搜尋 heuristic。

## ADDED Requirements

### Requirement: 交點證據只可對完整相同的輸入重用

R1：系統 SHALL 僅對同一 root operation 內，完整輸入、數值政策及 predicate 相依 context 都可證明 exact-equivalent 的 `finite_junctions` 請求重用成功結果。對合格輸入，同 key 的原 predicate SHALL 只求值一次，後續請求重用其結果；不得重用其他 predicates 的結果。

等價 SHALL 保留所有座標的實際數值表示、first／second argument order、每條 line 的端點 orientation、signed zero 及實際 precision。系統 MUST NOT 以 rounding、quantization、approximate hash、bbox、任意排序或 tolerance equality 代替完整等價。函式未讀取的 segment identity／provenance 不作幾何結果相依，但 caller 自己的來源證據 MUST 保留。

#### Scenario: 同 root 完整相同的交點請求
- **WHEN** 同一 root 以完全相同、已證明安全的輸入與政策重複要求交點
- **THEN** 原 predicate SHALL 只執行一次，後續取得與第一次完全相同內容及順序的結果

#### Scenario: 相近但不完整相同
- **WHEN** 任一座標改變一個 binary64 ULP、signed zero 改變、first／second 交換、line 反向或 precision 改變
- **THEN** 系統 MUST NOT 視為原 key 的 cache hit；SHALL 依目前可證明的完整 context 重新計算或走原路徑

### Requirement: 暫時交點證據不得跨越 root operation

R2：新 evidence table SHALL 僅屬於一個既有 exact-source root 的一次實際 assessment，正常結束及例外離開都 MUST 清空。不得跨 root、DXF、Review、Resume、其他 operation 或 persistence 分享；不得新增 global、module persistent、LRU 或其他隱式共享 cache。Memo MUST NOT 成為回傳 model、ownership assessment、既有結果 cache key 或序列化狀態的一部分。

#### Scenario: 相同幾何出現在下一 root 或重新辨識
- **WHEN** 另一 root、另一 DXF、Resume 後或重新辨識要求相同交點
- **THEN** 本案 memo SHALL 從空狀態開始，不沿用前次 operation 的 entries

#### Scenario: Root 中途例外
- **WHEN** root assessment 因原 predicate 或 caller 例外中止
- **THEN** memo entries MUST 清空，例外沿原契約傳遞，不能留下可於後次操作命中的表

### Requirement: 命中與未命中必須對辨識結果透明

R3：Cache hit、miss、停用或 fallback SHALL 與執行原 predicate 得到 exact-equivalent recognition output，包含 final corner braces、candidate geometry、source handles、contours、rail/body hypotheses／relationships、ownership、ambiguity／unresolved、messages／diagnostics 及 deterministic ordering。正常獨立呼叫與既有 API 的無 provider 路徑 SHALL 保持原行為。

只有深不可變的成功結果可直接分享；不得因共享 mutable object 改變 caller。空交點是有效成功結果，不能誤當 miss 或 error。原 predicate 例外不得 memoize、掩蓋、轉為空 tuple 或改變 type／message。

#### Scenario: 成功且沒有交點
- **WHEN** 合格請求第一次成功回傳空 tuple，之後同 root 重複相同請求
- **THEN** 後續 SHALL 命中該成功空結果，不增加原 predicate executions，不改 caller 的空結果處理

#### Scenario: 原 predicate 失敗
- **WHEN** 原 predicate 對某輸入拋例外
- **THEN** 系統 SHALL 傳遞原 type／message，不保存失敗結果；之後同輸入仍執行原 predicate

#### Scenario: 完整 reference 比較
- **WHEN** 比較原 reference 與啟用 reuse 的相同來源輸出
- **THEN** 前述完整欄位與序列順序 SHALL exact 相等，不能只比較數量、geometry tolerance 或診斷是否減少

### Requirement: 所有來源與歧義證據必須保留

R4：重用範圍 SHALL 只限純交點座標結果。每次 caller 的 source／segment identity、support、terminal、ownership 解釋與診斷 SHALL 照原流程生成；不得重用含另一 caller provenance 的高階 evidence，或藉同座標清除原 ambiguity／unresolved。人工決策與正式 Workflow state ownership MUST 不受影響。

#### Scenario: 同座標來自不同 segment identity
- **WHEN** 同 root 內兩個 caller 以不同來源 IDs 提供相同完整幾何輸入
- **THEN** 可重用純交點，但每次建立的證據 SHALL 分別保留當前 source IDs／edge support，不得把先前 caller 的身份帶入

#### Scenario: 多宿主或原未證明狀態
- **WHEN** 原流程因競爭宿主、證據不足或其他原因保留未解
- **THEN** 啟用 reuse SHALL 保留全部原候選、理由、順序與 completion blockers，不得為取得收益刪除其中任一項

### Requirement: 無法證明完整等價時執行原交點判斷

R5：輸入型別、完整 key、政策／binding context 或 return safety 無法證明時，系統 SHALL 執行當時原 caller 會使用的 predicate，不儲存或使用未證明的 cache entry。Fallback MUST NOT 新增工程錯誤、改座標、改 tolerance 或改來源。發現真正 hidden mutable/context dependency 時 SHALL 停止本案 reuse 推進並回報，不透過猜測 key 繼續。

#### Scenario: 非標準數值或 mutable 輸入
- **WHEN** 輸入為 int、自訂 numeric、float subclass、nonfinite 或 mutable container，尚未證明可安全納入 key／共享回傳
- **THEN** 系統 SHALL 原樣傳入原 predicate，不先轉型；其原結果或例外均保留

#### Scenario: Operation 中相依 context 不再穩定
- **WHEN** 發現 precision 或已檢查 binding 改變，無法保證既有 entries 仍適用
- **THEN** SHALL 清空並停用該 root memo，執行原路徑；不得使用舊 entry 或新增不同的工程判斷

### Requirement: 效能驗收必須揭露實際執行與完整時間

R6：效能報告 SHALL 同時提供 total calls、eligible unique keys、hits、misses、bypasses、actual predicate executions、失敗／空結果、key／guard／lookup／insert overhead、predicate execution time、root total wall time、cache 狀態及計時方法。SHALL 先通過 `1941`／`178D`／`19D4` 的完整 reference 等價與 focused 淨收益，才測完整 Y05 第三層 S-BEAM；後者通過才測完整 workflow。

報告 MUST 保留原始樣本、run order、離散程度及無逐請求計時的完整 wall time。不得把 hit rate、cProfile cumulative time、observer 成本或 roots 加總當成已量得的完整 workflow 加速。

#### Scenario: 高 hit rate 但完整 root 沒有改善
- **WHEN** hits 很高而 key／lookup／guard 成本抵銷原 predicate 工作，或 wall-time 差異無法與重複波動區分
- **THEN** SHALL 不宣告性能驗收通過，保留全部數據並依停止 gate 處理

#### Scenario: 計數與 benchmark 範圍可核對
- **WHEN** 使用相同 source/code、既有 ownership cache 狀態及相同輸入做 paired runs
- **THEN** 報告 SHALL 可核對 `calls = hits + misses + bypasses` 與 `actual executions = misses + bypasses`，並分別揭露 root、S-BEAM、完整 workflow 的 wall time

### Requirement: 不得透過改規則或擴張 predicate 達成效能目標

R7：本 change SHALL 僅重用第一個選定 predicate `finite_junctions`。不得為效能改 corner-brace／ownership 工程語意、來源、tolerance、排序、cycle／contour／candidate 集合或採用近似刪減。安全性、等價或淨收益 gate 不通過時 SHALL 停止，不自動加入 `point_in_polygon`、`polygon_line_parts` cache、cross-root cache 或其他 scope；任何擴張 MUST 先依第一階段實測重新 review。

#### Scenario: 第一個 predicate 的收益不足
- **WHEN** focused 或完整案例反覆顯示新 memo 沒有可重現淨收益
- **THEN** SHALL 停止並回報，不改判斷規則、不刪 assertion，也不以其他 predicates 補 KPI

#### Scenario: 需要超出 scope 才能成立
- **WHEN** 實作發現必須跨 root、調整精度、刪輪廓或改既有 Workflow／持久化才有收益
- **THEN** SHALL 保留原流程，回到 review 決定是否另行規劃，本 change 不自行包含該擴張
