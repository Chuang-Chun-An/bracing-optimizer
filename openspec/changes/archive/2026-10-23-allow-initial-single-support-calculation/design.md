# 首次單支計算的設計

## 閱讀導航

- **P0 現在必讀（3 項）**：「方案摘要」、D1「把尚無來源建模為 session 狀態」、D2「套用時才建立正式成果」。
- **P1 實作前閱讀**：輸入與採用先讀 D1～D3；顯示與保存讀 D4；對照 [delta spec](specs/single-support-reoptimization/spec.md) 與 [tasks.md](tasks.md) 對應組。
- **P2 需要時再讀**：「相容性與保存」「風險與取捨」；工程依據見 `docs/DOMAIN.md`「單支重算的已勾鄰接範圍」，可先跳過 Waler、DXF 辨識演算法與搜尋調參。

## 方案摘要

在原單支流程加入「目前沒有成果來源」的 session 狀態。仍用目前分區完整幾何與原單支 Solver 產生暫存候選；只有明確 Apply 通過快照重驗後，才在目前正式成果副本建立容器並一次提交。之後重新開啟同區單支流程即可接續這個容器。

```text
選擇已分區目標 → 原驗證及完整分區幾何 → 判斷成果來源
  無來源：記錄缺席狀態及預計新增 ID
  有來源：沿既有唯一來源／多來源明選
       ↓
原單支候選生成 → 暫存預覽 → Apply 重驗來源及幾何
       ↓
在目前成果副本建立／替換 → lifecycle／摘要／保存投影 → Main 原子提交
```

「來源」是本次接續的正式成果；「預計新增 ID」只供 session 表示套用後的位置，不是預先建立的成果。「baseline」是搜尋當時的工程、來源及勾選快照；「lifecycle」沿既有格式描述保存布局的涵蓋範圍與判定適用性。

## 決策對照

| Decision | 影響的規格要求 | 實作任務 |
|---|---|---|
| D1 無來源狀態及 ID 避碰 | 「只重算指定支撐或完整雙路單位」 | tasks §1 |
| D2 套用時建立與逐支接續 | 「採用只替換目標並更新衍生資訊」「局部檢核不得冒充完整分區最佳解」 | tasks §2 |
| D3 缺席快照及提交資格 | 「套用前必須確認目前工程與鄰支快照」 | tasks §3 |
| D4 顯示及既有保存契約 | 「局部檢核不得冒充完整分區最佳解」「首次成果須以既有格式保存並可接續」 | tasks §4～§5 |

以上 requirement 均位於 [本次 delta](specs/single-support-reoptimization/spec.md)，任務見 [tasks.md](tasks.md)。

## 現況與約束

動機見 [proposal.md 的 Why](proposal.md#why)。本次已檢查的現況如下：

- `SingleSupportInputBuilder.build()` 先建立完整分區幾何，接著在 `support_result_containers()` 回傳空集合時拒絕；baseline 最後還會直接讀取既有 `result_items[result_id]`。只移除拒絕判斷仍無法啟動。
- `OptimizeSingleSupport.execute()` 只替目標單位生成候選；`check_single_support_candidate()` 已將缺少鄰支表示為 `no_neighbor`，不需重寫演算法。
- `stage_single_support_adoption()` 重建 baseline、驗證候選後，假設來源必然存在，對既有 `GlobalSolution` 新增／替換目標；完整時才重算完整工程摘要。
- `SingleSupportSolverDialog` 與 Main 採用訊息目前使用「重算」「替換容器」「原整組判定失效」措辭，首次建立需要適當呈現。
- `result_lifecycle` 已以 `current_member_ids`、`retained_member_ids`、`evaluated_member_ids` 和 assessment flags 區分完整性；目前 label 偏向原有結果失效，不宜直接暗示首次曾做過整區計算。
- DXF 的 `to_project_rows()` 保留空白 Zoning。本次保留使用者手動分區，不能把全份 Y1A 所有支撐隨意設成同區以滿足入口。

既有測試已有無已勾鄰支、目標缺失、雙路補回、局部通過但完整區違規、原子採用及保存時不重算的案例，可擴充其首次情境。

## 設計目標與邊界

以 session contract 的局部擴充支援「新增」和「替換」，共用 Solver、候選與 Apply 驗證。正式空容器、臨時 Project rows、第二套工程規則及新持久化模式均不引入。Product scope 詳見 proposal；這裡的選擇均屬 Application Workflow／Implementation Detail，不修改工程 Hard Constraint、Solver Preference 或搜尋 Heuristic。

## 決策

### D1：把尚無來源建模為 session 狀態

擴充 `SingleSupportInput` 的內部資料，使「既有來源 ID」可以明確為 `None`，而 `result_id` 繼續代表本次 Apply 後的目標成果 ID，讓既有 Main 採用投影可沿用。首次狀態由是否存在來源表達，不以空 `GlobalSolution`、空字串或 fabricated result item 代替。這是記憶體 session contract，不寫入 Project。

Builder 的流程：

1. 原全案基本驗證、非空 Zoning、完整分區幾何、target／shared unit 與操作準備檢查維持。
2. 可接續來源數為零時建立首次 request；一個時接續；多個時仍要求明確選擇。若呼叫端指定一個已不存在／不合歸屬的來源，仍拒絕，不能默認轉成首次計算。
3. 首次 request 的舊目標布局為缺席；最近鄰支仍由正式已勾來源查詢。相關既有成果若無法可靠解析，不把解析失敗吞成來源不存在。只檢查與本分區／成員有關的成果，不擴大全案禁用。
4. 首次預計 ID 優先使用分區名稱（與既有分區成果一致）。若全域 `result_items` 已有同 key 的無關成果，選擇一個可辨識、穩定、未占用的分區衍生 ID；精確字尾屬內部選擇。成果歸屬仍以既有 `lifecycle.scope_key` 為準，不用 key 推測分區。
5. ID 在 request 中固定，並記錄它尚未被占用；套用時不得重新挑另一 ID。沒有正式預留、沒有在 Run 時改 dirty。

拒絕替代方案：先建立假成果以沿用舊 builder，會使取消／失敗留下正式空資料；每支另建容器則破壞接續與既有來源選擇語意。

### D2：套用時才建立正式成果

`stage_single_support_adoption()` 先依 D3 完成重驗及既有合法性／間距檢查。首次分支在目前 `ProjectResultModel` 的深拷貝中建立一個 support item，以既有 `GlobalSolution` 保存目標完整單位的實際 plans。其他欄位採既有結構所需預設，不呼叫分區搜尋，也不替其他成員生成布局。已有來源分支維持現有 no-op／替換／可見性政策。

首次普通支撐或雙路兩實體均為 changed adoption；新 item 與所有新增 members 預設可見，逐支來源記為 `automatic`。`current_member_ids` 取目前完整分區，`retained_member_ids` 取實際 plans。

| 涵蓋情況 | engineering_assessment | optimization_assessment | evaluated_member_ids／工程摘要 |
|---|---|---|---|
| 首次套用後仍缺其他成員 | `invalidated`（完整判定不適用） | `invalidated`（無適用整區搜尋結論） | `[]`，沒有曾完成的完整評估；不製造 aggregate／comparison evidence |
| 分區只有本次完整普通或雙路單位 | `preserved` | `invalidated` | 依既有完整摘要計算路徑填全區 IDs 與完整工程摘要 |
| 後續逐支補入但仍缺成員 | 沿既有部分成果政策 | `invalidated` | 首次來源仍保留 `[]`；既有歷史來源保留其原 evaluated 範圍 |
| 最後一個缺失單位補齊 | 完整工程重算後 `preserved` | `invalidated` | 全區 IDs 與完整工程摘要，不重排舊布局 |

`invalidated` 沿用現有二值 assessment contract，表示沒有適用判定，不憑此聲稱曾經完成計算。空 evaluated 範圍表示這份新部分成果沒有先前完整工程評估。已用記憶體 probe 驗證：既有 lifecycle validator 及 `ProjectSerializer.validate_for_load()` 接受 schema 4 的此種表示；probe 沒有寫入專案檔。這只證明結構相容，功能 round trip 與畫面仍須實作測試。

summary、elevation evidence、時間與保存投影沿現有 staged 路徑準備，全部成功才交回 Main。Main 以既有 runtime outcome 同次提交成果、dirty 與本輪正常候選 cache；任何 staging 失敗均無正式副作用。只有成功建立時才產生新時間；後續取消、保存與 no-op 不更新時間。

拒絕替代方案：將部分布局當完整小分區評分，會錯改幾何／coverage；把局部通過設為整區 valid，會混淆工程結論。

### D3：缺席也屬於必須重驗的快照

首次 baseline 除既有工程、shared、完整分區 membership、勾選與鄰支 facts，還記錄來源為缺席、同區可接續集合為空，以及預計 ID 尚未占用。既有來源 snapshot 及多來源選擇保持原政策。

Apply 在目前正式 state 重建 request，再明確比較來源模式及 ID：

- 原本是首次、現在有同區來源（即使完全隱藏）時拒絕；不得自動轉換成替換或選第一個來源。
- 預計 ID 被占用時拒絕；不得覆寫、換 key 或抹除無關成果。
- 目標／shared 輸入、完整分區幾何／membership、勾選集合或鄰支 facts 變動仍按原 baseline 拒絕。
- 無關分區的正常成果更新，只要 registry 資格、來源缺席與本次 ID 仍成立，必須保留並允許在目前 state 副本建立首次成果。不能把整份 results dict 納入首次 baseline 而造成無關更新都拒絕。

所有正式採用仍由 `SolverOperationRegistry`、mutation／adoption guard 和原提交邊界共同保護；本次沒有新增並行編輯。與現有工程修改有成果 effects／無 effects、全量取消及 CAD 政策保持一致。無既有成果時的模態晚到編輯也不能繞過原 guard。

拒絕替代方案：只看目標 pieces 或勾選鄰支，會漏掉同區新增但隱藏的成果；只查預計 key，會漏掉同區以其他 key 新增的結果。

### D4：共用成果投影與既有保存格式

Dialog 由 session 是否有來源區分「首次計算／新增分區成果」及「重算／替換來源」，不顯示內部 sentinel。Run／預覽不改主畫面。Main Apply 完成訊息不再對首次成果宣稱「原整組最佳化失效」。

沿 `result_lifecycle.assessment_view` 及既有主畫面投影統一解釋 applicability；在完整判定不適用且沒有原完整 evaluated 範圍時，使用「完整分區工程檢核不適用」等中性文字。沒有適用最佳化判定時可統一使用「分區最佳化結論不適用」，或在有可靠既有證據時保留歷史失效描述；不能單靠 `automatic` 來源猜測曾做過全區搜尋。這些是衍生顯示，不新增 persisted「首次」旗標。Main 成果樹、詳細資訊與材料範圍使用同一語意，避免各自從 `GlobalSolution.valid=False` 把缺失誤判成工程不合法。

`ProjectResultModel` 的既有序列化、材料統計與 exports 仍只讀正式 plans、visibility、來源與 lifecycle。首次部分成果的 placeholder aggregate 不作為分區評估展示；完整工程摘要仍透過現有 evaluator 計算。局部 pairs／minimum／候選數只在 session 存在，不能為識別首次狀態把它們寫入 diagnostics。

人工 Editor、工程修改與清除仍消費同一正式 item 及 lifecycle，不建立首次專屬保存或材料旁路。既有容器、舊檔缺省與歷史工程值不由 Save／Open 改寫。

## 架構對齊（Architecture Alignment）

本次沿用現有架構及依賴方向，沒有新 layer 或 architecture exception。

| Layer／Owner | 本次責任 |
|---|---|
| Presentation：Main／單支 Dialog | 操作、顯示來源模式、呼叫 Application、採用 staged outcome 後刷新 |
| Application：single_support_input／adoption／result_lifecycle | 來源／absence 快照、成果 ID、交易準備與 coverage／applicability |
| Algorithms／Domain | 沿原候選、工程驗證、雙路與 certified Jack evaluator；不讀 UI 或 files |
| Infrastructure | 沿既有 Project／Excel／DXF adapter，不新增格式或首次計算規則 |

正式輸入的唯一來源為 `ProjectDataModel`；正式布局／visibility／來源的唯一來源為目前 `ProjectResultModel`；暫存 request 與候選只作快照，不成為第二套正式 state。依賴仍為 Presentation → Application → Algorithms／Domain，沒有 Domain → UI／Infrastructure。

## 相容性與保存

沿現行 schema 4、lifecycle version 1、既有 Support item shape。新增的來源模式僅在記憶體，不存入 project.json。不升級舊檔、不新增 migration、不重算載入 verdict。首次成果可經既有保存／重開後再由 `support_result_containers()` 按 scope／members 找回，即使 ID 曾因避碰而有字尾。

回退程式時，新結果仍是既有格式的部分／完整支撐成果，可依舊功能查看或接續；新版本的首次入口能力則隨程式回退而消失。部署不需要改使用者原始 DXF 或既有專案。

## 風險與取捨

- [逐支順序影響可用候選] → 明確標示局部單支範圍，不自動調整前次布局；需要協調時使用原分區求解。
- [新部分成果的 `valid=False` 或零預設被誤顯示為工程不合法／已評分] → D2 的 lifecycle 與 D4 共用顯示 gating；測試主樹、詳細資訊、材料與保存重開。
- [首次與重算模式切換誤覆寫] → D3 同時驗證來源模式、同區來源集合及預計 ID 缺席；拒絕而非靜默合併。
- [新容器繞過舊無解／非法鄰支問題] → D1 只移除成果先決條件，所有工程、準備與來源解析 gate 保留。
- [Y1A DXF 還有未處理的 Review／高程／分區問題] → 測試明確完成 Review、正式匯入及分區後驗證本功能；記錄真實阻擋原因，不修改 DXF 或放寬規則來讓案例通過。
- [GUI／延伸測試環境限制或既有失敗] → 把 Application 驗證與 GUI 驗證分開記錄。前次檢查中 Tk 無法建立；`test_dxf_initial_zoning` 的舊分區入口測試替身缺 `_check_calculation_basics`，不將其當成功或順手修復無關流程。若仍存在須與本次 regression 區分並回報。

## 驗證與導入

先做 builder／absence 快照，再做首次採用／補齊與失敗原子性，接著更新入口與顯示並完成既有格式 round trip／匯出。保留原無鄰支、500 mm 邊界、排序、shared、cache／no-op 及既有來源選擇回歸。

Y1A 驗收使用 repository 的 `tests.sample_dxf_assets.Y1A_DXF_PATH`、既有圖層 mapping 與 Review 流程；僅在隔離的測試狀態完成所需 Review 決策、高程與設計分區，不改原始檔或使用者 Project。必須確認未呼叫分區求解、Run 未建立成果、Apply 才新增並可保存重開。實作後才更新長期 Workflow 與主 capability Purpose，最後依 tasks 做 OpenSpec implementation verification。

沒有待決的產品或架構問題；ID 字尾字樣及 UI 版面微調是可在既定行為內決定的 implementation choices。
