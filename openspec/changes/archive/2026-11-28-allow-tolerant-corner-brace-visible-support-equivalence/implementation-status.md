# Apply 狀態：Stage B Stop Gate

## 閱讀導航

- **P0 現在必讀**：本頁「結論」及「具體阻擋」；[design.md](design.md) Stop Gate 3。可以先跳過大型 raw ledgers。
- **P1 實作前閱讀**：[tasks.md](tasks.md) 尚未勾選的 Stage B–F；本頁「需要 review 的設計問題」。
- **P2 需要時再讀**：本頁證據連結；[planning-evidence.md](planning-evidence.md) 是前次 planning 研究，不代表本次 Apply 已驗收。

## 結論

2026-11-24 已依使用者的「請 apply」開始實作本 change，完成 **6／31 tasks**：1.1–1.5、2.1。**尚未完成 Apply**。Stage B 已發現不能接受的候選 counterpart 缺口，停止新增正式分流，待 review；沒有將研究結果接到正式 route，也沒有定稿 production 誤差。

正式路徑仍為 **67 canonical／82 legacy**，本次核准新增 canonical roots 為 **0**。六個 composites 維持 legacy。隔離重播保持所有原 scope decisions／route／operation context；它不會產生正式 owner 或 scope proof。

## 已實作及驗證

`dxf_import/corner_brace_visible_support.py` 新增尚未接入正式 caller 的 private pure predicate／immutable projection：

- 使用呼叫者明確傳入的 exact decimal Fraction 誤差；有限距離、方向漂移與端部偏差皆有界；任何正 gap 拒絕。
- 幾何總序選取原本已存在的完整 representative，每個 member 直接驗證，禁止近似鏈傳遞。
- 保留原 binary64、方向、順序、handles、segment IDs、Block path／transform、linetype 及個別 coverage；projection 仍保留原 scope decision，不能冒充 proved bundle。
- 原 exact union／bundle／partition 函式不改。沒有修改正式 scope guard、terminal／ownership winner、人工 mapping、schema 或 persistent cache。

新增 `tests/test_corner_brace_tolerant_support.py`，20 個 focused tests 包含五值 exact 等號、正反向、gap／subnormal／ULP、signed zero、近似鏈、多代表、scope boundaries、Nested Block WCS 及 operation lifetime。Stage A 的 126 個相關 regression tests 全數通過；後續 118 個相關 checks 重跑亦通過，最後 helper 20 個 tests 再次通過。這些測試不等於 Stage B–F 已通過。

測試原始結果：[Stage A](../../../tmp/corner_brace_tolerant_apply_20261124/01-stage-a-tests.json)、[後續 regression](../../../tmp/corner_brace_tolerant_apply_20261124/10-final-focused-tests.json)、[最後 helper](../../../tmp/corner_brace_tolerant_apply_20261124/10-final-helper-tests.json)。

## 五值全檔幾何觀察

掃描 463 source groups／16,355 segments 的 812,909 個同 root line pairs；其中 39,790 pairs 經 exact rational measurements，其餘經保守負例界排除。以下是**隔離計算觀察，不是安全採用核准**。

| ε mm | scope 合格的新幾何 pairs | 實際同代表且直接合格 pairs | direct alias edges | equivalence groups | 影響 roots | 已知152命中 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1e-11 | 12,728 | 12,037 | 2,153 | 1,007 | 76 | 0 |
| 5e-11 | 18,503 | 18,406 | 3,278 | 1,337 | 143 | 133 |
| 1e-10 | 21,767 | 21,755 | 3,559 | 1,302 | 143 | 152 |
| 5e-10 | 22,695 | 22,695 | 3,721 | 1,346 | 143 | 152 |
| 1e-9 | 22,735 | 22,735 | 3,727 | 1,348 | 143 | 152 |

`1e-10 mm` 是五值中涵蓋152對的最小值，**不是可採用數值的結論**。全檔額外獨立工程用途的安全 review 尚未完成。143 包含原67 canonical controls，不能把它當新增可採用 roots。

Shared representative 的間接 pairs 另列；A/B 有正 gap 但原本已有完整 C 分別覆蓋 A/B，不代表 A/B 直接等價、連通或 authority 可延伸。不得把 shared-pair 數當 direct 合併數。

完整證據：[summary](../../../tmp/corner_brace_tolerant_apply_20261124/05-five-epsilon-pair-summary.json)、[逐 pair 幾何／scope／原始 bits／工程用途](../../../tmp/corner_brace_tolerant_apply_20261124/05-five-epsilon-matching-pairs.csv)、[shared-representative ledger](../../../tmp/corner_brace_tolerant_apply_20261124/05-five-epsilon-shared-representatives.csv)。

## 具體阻擋

`1e-10 mm` 下，以下 **16 個舊 legacy raw bodies** 的 selected supports 經直接 representative mapping 後，在新 raw bodies 中沒有相同的 physical selected-support 組合。每筆舊 mapped key 的 multiplicity 都是1，並且也找不到 width／midline 同時在1e-10mm內的替代 body；未接受任何消失。

| root | legacy raw bodies | tolerant raw bodies | 無 physical counterpart 的舊 bodies |
| --- | ---: | ---: | ---: |
| 178D | 31 | 25 | 6 |
| 18AF | 15 | 11 | 4 |
| 18B1 | 9 | 11 | 4 |
| 19D1 | 9 | 11 | 2 |

18B1／19D1 的 body 總數增加，仍有舊候選消失，證明不能只用數量比較判安全。

178D 的具體例子：原 body `FB8437EBCF5627E2D11C1EB56510A9E5E6B7418C24340A40D5E1074159E2FBCA` 的 mapped rails 是 `{24}`／`{36}`，最近新 body 是 `{24}`／`{35,36}`。support35 是長約12mm的實際有限線，與36的 normal offset 約25mm，遠大於ε；它沒有與36被近似合併。新 body 額外選取這條獨立支持，midline 差約 **0.1154734411mm**、width 差約 **0.2309468822mm**。這不是1e-10mm內的候選重複表示證明。

這涉及已存在的25mm maximal RailTrack window 與近似 covered source 被代表支持取代後的 hypothesis 差異。觀測的 offset 在不同既有方向投影下包含25.0與25.000000000007276mm；沒有因此放寬或改寫該門檻。其他消失 subjects 最近的新幾何亦可能相差約12–19mm，部分更大。

這個阻擋不是「把相隔25mm的工程線誤合併」。幾何 predicate 沒有合併35與36；問題是**合併其他近似來源後，獨立支持組合的候選不再成立，尚無本政策允許的保留 counterpart**。

逐筆原 body、selected IDs、direct aliases、原來源 metadata、最近新 body、width／midline 及 native ownership 資料已保存：[16筆清單](../../../tmp/corner_brace_tolerant_apply_20261124/09-stop-gate-subjects.json)、[178D有限支持與25mm投影](../../../tmp/corner_brace_tolerant_apply_20261124/09-stop-gate-boundary.json)、[native replay snapshot](../../../tmp/corner_brace_tolerant_apply_20261124/09-stop-gate-native.pickle.gz)。可重算 `tmp/corner_brace_tolerant_apply_20261124/freeze_stop_gate.py`。

依 design Stop Gate 3／visible R9，不接受無唯一工程 counterpart 的消失，停止新增正式 adoption。四個 roots 已有具體不合格證據；其餘72個 Block roots尚未完整驗收，不能預填R1。沒有將舊T2清單自動轉成新分類。

## 其他已做觀察及限制

- 已完成143個單一root的 exact及五值 core／ownership重算，共858筆 native artifacts，另做control及六種完整 downstream 隔離重播。六個composites沒有取得新的 scope permission。
- 原候選 boundary 只收到保留 carrier 的來源選項缺口，已在**分析 harness**試驗以原未選 raw carriers 投影到 catalogue。沒有將原始重畫線回灌 relationship occluders／ownership votes，亦未實作正式 consumer 接點。
- 每種 downstream 重播的正式數量均60 CornerBrace／60 relationships／290 diagnostics。這只證明數量觀察；完整全文、owner、ordering、人工 target 及來源語意尚未驗收，不能宣稱等價。
- 五值下缺相同 selected-support counterpart 的舊 raw bodies總數依序為8／8／16／32／32。尚未將它們全部作最終R分類。Exact canonical對照沒有這項缺口。
- 原14筆18B0×6、1941×6、19D3×2重新找到14個唯一 selected-support mapping，其中7筆原core signature仍存在；不能把14筆一概描述為本次消失。terminal／ownership／relationship及target完整review尚未完成，接受消失數0，task2.4未勾選。[逐筆初步資料](../../../tmp/corner_brace_tolerant_apply_20261124/09-fourteen-current-partial-review.json)。
- 全量 terminal／contour／ownership comparator 在Stop Gate後中止，僅完成65／715個root-valuecases；部分結果不能用於全76roots的安全結論。[進度](../../../tmp/corner_brace_tolerant_apply_20261124/08-evidence-progress.json)。
- Stage C人工／高程／Resume／atomicity、Stage D正式接合、Stage E四檔正式controls與六composites新盤點、Stage F性能尚未完成；不把歷史研究當本次已通過。

## 正式結果與效能

Control replay與本次固定的World／Review／Debug references完全一致，149筆原route/context proof不改。正式caller未接入新helper，scope、activation、recognition、Importer、terminal／ownership程式未改；正式預期仍是原結果，沒有核准新的diagnostic expected。

未執行Stage F paired benchmark，沒有核准加速秒數或百分比。分析artifact所記錄的含observer／JSON／gzip時間不作性能驗收。Seed reuse仍暫停、未建立，不拿先前12–17秒模型與本次相加。

## 需要 review 的設計問題

先釐清如何在「每個近似支持只計一次、25mm maximal windows不改、不得近似body／terminal／ownership、不丟獨立候選」的既定契約內保全上述subjects。不能只修catalogue boundary便宣稱raw hypothesis缺口已解決；也不能把加入獨立support35的新body視作舊body的重複而直接批准。

若需要新track／body政策或接受例外，必須先回planning review，本次不自行放寬。現有政策已足夠判定不可直接接受這16筆消失，沒有要求使用者猜選幾何target。

停止也遵循 [openspec-apply-change skill](../../../.agents/skills/openspec-apply-change/SKILL.md) 的指示："Implementation reveals a design issue" 時暫停並建議更新artifacts。此處原因是具體候選保全衝突，不是一般fixture／observer問題。沒有sync main specs或archive。

## 最後檢查

OpenSpec strict validation通過、0 issues；CLI task狀態6／31。相對Apply開始的1,696檔manifest，既有檔案只有helper與tasks變動，另新增helper tests及本報告；36個原研究來源hash全部相同。主specs、archives、DXF、golden、saved corpus未改，新helper的正式caller數0。[完整性結果](../../../tmp/corner_brace_tolerant_apply_20261124/11-final-integrity.json)、[strict結果](../../../tmp/corner_brace_tolerant_apply_20261124/11-openspec-strict-validation.json)。
