# 成果歷史與目前驗證設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「唯一方案與選用來源」、D2「驗證狀態與觸發」、D3「只驗證當前固定排列」。先理解資料與驗證，不必先讀序列化。
- **P1 實作前閱讀**：工程修改看 D4；Dialog／結果頁看 D5；輸出看 D6；保存看 D7。每組 tasks 有對應閱讀範圍。
- **P2 需要時再讀**：D8 相依整合、D9 驗證證據與風險／回復。可先跳過搜尋內部、DXF 辨識及未涉及的 UI。

## 方案摘要

動機與範圍見 [proposal.md](proposal.md)。在現有 `ProjectResultModel` 內建立單一方案清冊、計算批次與逐構件選用；所有入口透過 Application staged adoption 新增。另設獨立 Application 結果驗證用例，讀當前 Project 與固定排列、共用工程 evaluator；Presentation 只顯示其最新結果。輸入改變不刪方案，改勾選不自動驗證。

名詞對應：`PlanRecord` 是一個構件的一份實際排列；`CalculationBatch` 是一次成功正式加入；`selected_plan_ids` 是結果頁勾選；`CurrentValidation` 是目前條件下最新合法性與原因，不是歷次評估日誌。這些是本次局部模型概念，不建立通用事件儲存系統。

## 決策對照

| 決策 | 選擇／原因 | 拒絕的替代方案 | 規格／任務 |
|---|---|---|---|
| D1 | 正式方案只存一次，批次及勾選只引用 | 按入口複製整區容器，形成多份真相 | [歷史](specs/result-history-selection/spec.md)；tasks 1、3 |
| D2 | 最新驗證＋適用證明，兩種明確觸發 | 勾一次就全驗、只靠 dirty bool 或沿舊 valid | [驗證](specs/result-validation/spec.md)；tasks 2 |
| D3 | 固定 actual pieces，共用 pure 工程評估 | 用搜尋代驗證、套舊 context 或自動修尾塊 | 驗證各方案／組合；tasks 2 |
| D4 | 工程實質修改整份待驗證，刪構件才刪歷史 | 繼續維護逐欄布局清除矩陣 | [工程影響](specs/engineering-input-change-impact/spec.md)；tasks 4 |
| D5 | 支撐候選操作基準＋結果雙頁籤 | 圍令另創文字操作、所有入口堆成一棵樹 | [候選](specs/single-waler-candidate-selection/spec.md)、歷史；tasks 5～7 |
| D6 | 預覽與匯出使用同一狀態投影 | exporter 自己檢核、匯出前自動驗證 | [Excel](specs/excel-result-export/spec.md)、[DXF](specs/dxf-result-export/spec.md)；tasks 9 |
| D7 | schema 5／result format 1，讀舊相容檔 | 沿 schema 4 讓舊程式忽略歷史、全面重算遷移 | [相容性](specs/project-schema-compatibility/spec.md)；tasks 1、8 |
| D8 | 保留材料來源與 Solver guard，取代清除政策 | 按 v1／legacy 長期維護兩套成果政策 | proposal 相依段落；tasks 4、10 |
| D9 | 以真實序列、邊界與失敗注入驗證 | 只驗 GUI 截圖或鏡像內部實作 | tasks 10 |

## 現況與設計邊界

已檢查下列直接相關來源，並區分現況與新增設計：

| 現有來源 | 觀察 | 設計影響 |
|---|---|---|
| `waler_solver_dialog.py:_display_results` | 文字 Top 5 後 callback 全部入庫 | 運算與預覽不提交，Apply 才送一案 |
| `single_support_solver_dialog.py` | 候選 Treeview、單一 Canvas、details、Apply | 以此互動與排列為圍令基準 |
| Main `_refresh_results_tree`／`ProjectResultModel` | 支撐按區內 plans、圍令按方案 item；visibility 分散 | 新清冊／選用為真相，舊形狀僅過渡 projector |
| `single_support_adoption.py` | 更新某容器 target、完整時重算容器全區、相同排列 no-op | 新增批次，改以實際 selected 組合驗證；另次成功計算不以排列相同消除 |
| `engineering_input_editing.py`／`engineering_result_changes.py` | 比較有效 facts、shared closure、刪布局 | 只保留草稿驗證／交易與純改名，成果改為統一待驗證 |
| `plan_editing.py` | 支撐共用 evaluate_single_support；Waler recalculate 會取 result_context 並重新解析尾端 | 新驗證使用目前輸入與固定完整布局，不能直接照抄重算路徑 |
| `support_comparison.py` | saved evidence 投影與完整 producer 分離 | 只有新驗證 producer 產生當前配對，不把讀舊證據當重驗 |
| `support_result_contract.py` | piles／group／placements 須與目前 source 相符 | schema 5 分開「布局結構」與「目前工程 context」 |
| `dxf_result_export.py` | 工程線長與配置總長不符會拒絕 | 工程長度不符允許原布局＋狀態；零長線／結構錯誤仍拒絕 |

不改搜尋前準備、評分公式與 hard constraints。新的結果驗證可收集局部無法評估問題，不更改自動搜尋／人工 Editor 的既有全案 gate。沒有新依賴或 framework。

## 決策

### D1：唯一方案與選用來源

`ProjectResultModel` 擁有下列資料。UI、匯出及保存不得各自再維護一份 visible bool／selected mapping。

| 資料 | 內容與約束 |
|---|---|
| `plan_records[plan_id]` | `(member_kind, member_id)`、`batch_id`、完整 ordered actual pieces、可取得的 candidate rank／產生分數、automatic／manual／unknown；plan_id 與顯示名稱無關 |
| `batches[batch_id]` | 來源 single-waler／single-support／zone-support／global-waler／legacy-import、順序、可靠時間（可缺）、現存 plan IDs；無方案不留空批次 |
| `selected_plan_ids[member_ref]` | 零或一個 plan_id；record 必須屬同構件。勾選是正式資料，不是 Tree selection |
| `current_validation` | 最新單支及組合結果、完整性、全部原因及 freshness，不保留 verdict 歷程 |

plan 的完整 actual pieces 是唯一排列來源，segments、joints、Jack center 與材料明細皆投影／推導，不再讓多個 payload 可獨立修改。Waler 要保存當次實際採用的尾端調整塊（若有），不能只存 Steel segments 後每次偷偷 resolver 換塊。Gap 是對當前有效長度的衍生值，可為負以表達工程違規；不因不合法修正材料。

正常採用以 operation execution＋明確 adoption event 身分確保重送冪等；另一次計算得到相同排列仍新增 batch／plan。完整 shared 採用同一 event 同次新增兩 lane。分區／全域立即成功自動新增；兩種單支只有選定 Apply 才新增。所有新案直接替換該構件選用，舊案保留。解除破壞性人工覆蓋確認，但不解除 stale／ACK／projection guards。

過渡期間可由新模型產生舊 `result_items`／Support GlobalSolution 的唯讀 adapter，供尚未改完的 renderer／formatter 使用；adapter 不能保存為第二份 authoritative payload，所有 mutation 必須回 Application 清冊入口。完成改動後不得依「改了哪個頁籤」才同步另一份資料。

### D2：驗證狀態與觸發

採最新判定，不做合法性版本史：

| 層次 | 主要 state | 補充資料 |
|---|---|---|
| 各方案 | pending／passed／failed／not_evaluable | ordered issues、必要 factual geometry、當前 signature |
| 勾選組合 | pending／passed／failed／incomplete／not_evaluable | missing IDs、selection conflicts、geometry issues、全部 pair outcomes、最小距離（可缺） |

組合必須另有 completeness 與 known violations，不讓單一總狀態遮掉「有缺失也有已知違規」。顯示順序：過時時 pending；否則已知違規先顯示未通過並附未完成／無法評估；無違規但有必要前提無法評估則無法完成；再依缺失顯示未完成；所有必要項目完成且通過才 passed。已檢查 boundary 的距離可顯示為局部明細，但有缺失時不得用它冒充完整全區最小距離。資料壞掉與工程 invalid 不混成一個 false。

觸發矩陣：

| 事件 | 單支驗證 | 組合驗證 | 是否執行完整驗證 |
|---|---|---|---|
| 有效新計算成果正式加入 | 先 pending | pending | 自動一次，全部歷史＋目前組合 |
| 明確按結果驗證 | 重新評估 | 重新評估 | 是 |
| 改勾／整批選用／取消勾選 | 原結果保留 | pending | 否 |
| 實質工程／材料／庫存修改 | 全部 pending | pending | 否 |
| 人工確認 changed | 該案可記目前 Editor 單支結果，其他案不變 | 依選用內容是否改變標 pending | 不自動全驗 |
| 純改名／備註／no-op | 保持（改名轉移引用） | 保持 | 否 |
| 載入／保存／預覽／匯出 | 檢查證明 freshness | 同左 | 否 |

一次自動驗證發起於成功 adoption 後，不在每列 UI refresh／每支新 plan 個別發起。新案已提交後驗證失敗，保留新案及 pending／錯誤提示，不回滾計算採用。預期的工程資料問題作範圍結果，整體非預期錯誤不得提交部分成功綠燈。

驗證使用不可變 snapshot，包含：目前有效輸入（含材料／庫存／來源衍生條件）、所有 plan layout revisions、selected mapping、規則版本。使用 canonical 可序列化 facts 比較，排除備註／視窗選取等非語意欄位；保留有限小數禁接點精度。新判定附對應 `input_signature`、`plan_signatures`／`selection_signature` 及 rule version；完成時重比，語意不同就丟棄，不自動循環再跑。單純 input revision 計數僅作 runtime 快速拒絕，不能取代檔案載入後可重建的證明。純改名用已知 typed mapping 轉移 signature 引用並重建等價身分，不跑 evaluator；無法證明則拒絕改名而非猜。

### D3：只驗證當前固定排列

新增 Application `ValidateProjectResults`（名稱可按現有命名調整）負責協調；重用 `engineering_facts`／input builder 的有效輸入解析、工程 validator 與 `support_comparison` 完整 producer。必要時抽出窄的 pure context-builder，允許逐範圍收集無法評估原因；不得透過建一份缺少其他構件的假 Project 來跳過相依幾何或高程關係。原公開自動／人工 builders 的全案 gate 保留。

每個 plan 以當前 Project 找到正式 owner、目前有效材料、幾何長度、柱梁／輔助來源投影、端型、高程與接點。不可使用 plan 內舊 piles、forbidden points 或材料 snapshot 當目前條件。Support 固定 pieces 交同一 `evaluate_single_support` 及完整 hard issue 蒐集，重新推導 actual Jack facts。不要用 `plan_matches_jack_targets`／search preflight 判人工工程合法性；搜尋 preference 可作資訊，但不改 hard verdict。

Waler 使用共用 `evaluate_waler_plan` 的 joint／料長／禁接點規則及 tail 純驗證 primitives。現有 `WalerPlanEditing.recalculate` 會 resolver 尾塊，因此不能直接當「不改排列」驗證器：先保留既有 actual tail，再以目前長度及相同合法尺寸／Gap 規則驗證固定 pieces。若既有 core 只回傳 canonical 新尾塊，需窄化抽出固定 tail 檢查或以現有 pure 規則組合，不能把 evaluator 產生的另一塊寫回原方案。修改 core API 若必要，保留 automatic／manual scoring compatibility 回歸。

組合以所有目前正式分區成員建立原有完整幾何 ordering／common frame，再從 selected mapping 取每支實際 layout。只對兩端都有可用 facts 的原 consecutive boundaries 比全部 physical Jack Cartesian pairs；shared 外部逐 lane、內部不比較。任一 lane 缺勾則列缺失，其餘 facts 可檢查但 shared 完整契約不得通過。缺 B 只留下 A–B、B–C 未完成，不建 A–C。B 真正刪除後，下次按新的正式幾何建立鄰接。

保留 Domain 的 5°、1 mm tie、signed direction、共享排列與精密投影規則，以及 `>=500 mm` 等號；不加跨高程自動跳過，也不比非相鄰或跨 Zoning 支撐。若目前幾何／高程無法建立可靠前提，標 not_evaluable 並列原因。局部已有工程 invalid 但 facts 可解析者，仍盡量列出其實際 pair 問題，不用「不合法」讓其從 selected 集合消失。

### D4：工程修改、刪除與 runtime guard

Main 完整 MemberDraft、材料定義／庫存、CAD 及分區設定的 accepted mutation 統一進 Application 成果效果：保留 plans／selected，工程資料實質變更就整份 validation pending。移除 `engineering_input_editing` 用以決定清除哪些 plans 的 branch，但保留輸入驗證、來源 contribution 重建、改名 R3 typed reference 檢查、staging 與原子 commit。只有備註／不參與工程的來源說明及純改名可不 pending，避免再製另一套依賴矩陣。

已實作的設計設定分支必須具體改接同一個「保留 plans／selected、使目前驗證 pending」Application API，不能只接一般欄位而留下旁路：

| 現有入口／函式 | 目前成果 effects | 本次改接 |
|---|---|---|
| `main.py:SupportInputApp._commit_support_design_edit` → `support_design_editing.py:SupportDesignEditing.prepare`／`_prepare_results` | 設定交易準備後進專用成果修改 | 保留清冊驗證、row 材料投影、baseline 與 commit；成果改由統一 pending outcome，不再額外成果重驗確認 |
| `engineering_input_editing.py:EngineeringInputEditing.prepare` 的 v1 Zoning／material 分支 | 再轉入 `SupportDesignEditing.prepare` | 同樣接統一 pending API，不能繞回舊同步／拆分 |
| `material_spec_editing.py:MaterialSpecEditing.stage`／`_staged_outcome` | 重命名規格會更新 form 引用及方案材料；其他 invalidation 分支可建立空 result model | 保留 form／row／庫存引用完整同步與設定結構驗證，成果改保留 normalized plans／selected 並按實質效果 pending；不得重置全部結果或暗中呼叫材料 issue 重驗 |
| `support_design_result_changes.py:stage_design_result_changes` | 依序 `rename_design_scopes`、`regroup_design_results`、`sync_design_materials`，再驗保存投影 | 保留純改名語意／必要資料檢查；移除 regroup／material issue 刷新串接，改一次 pending，不能保留 no-op wrapper 暗中執行舊函式 |
| `support_design_result_changes.py:sync_design_materials` → `_sync_material` → `support.validate_support_layout` | 立即改 `validation_issues`、`not_evaluable_checks`、`valid`／`reason`，含 `invalid_steel_length`、`invalid_jack_separation` | 修改設定時只更新有效材料來源／顯示並 pending；這些當前工程 issues 只由 `ValidateProjectResults` 重新產生 |
| `support_design_result_changes.py:regroup_design_results` | 依目前分區 buckets 深複製容器、分配 key／UUID、寫 retained source | runtime 不再呼叫，現有 plan／batch／selected 身分不變；分區從 current owner／resolver 投影，不搬／拆容器 |
| `project_results.py:ProjectResultModel.support_item_view` → `support_design_sources.py:support_source_view`／`source_container_keys` | 以同 set 及同 scope 拼回來源視圖 | schema 5 改讀 normalized plan／batch；legacy 同 set 全範圍聚合只留在 schema 4 讀取 adapter |
| `main.py:SupportInputApp._adopt_support_plan_edit`、`single_support_adoption.py:stage_single_support_adoption` → `support_design_sources.py:consolidate_edited_source` | 人工／單支採用後重整同來源容器 | 新格式改為依 plan／batch 操作，不再整併／刪容器；人工直接覆寫、新計算追加語意照 D1／D5 |

`refresh_saved_projection` 的材料摘要刷新仍可重用純投影責任，但不得藉刷新呼叫 evaluator。v1 材料 resolver、空白備援、兩入口及 width comparison 不移除；有效新材料用於下一次驗證與目前材料顯示，不改 actual pieces，也不因舊 issue 重驗成功直接恢復綠燈。改派只更新 input 的 Zoning／材料來源，驗證 pending；純穩定 zone ID 改名保留原非工程變更例外。

正常工程修改不再有成果清除確認；既有未提交草稿三選守衛不變。真正刪構件沿現有明確刪除操作確認，摘要包含全部歷史數與人工識別，確認時重驗 effects baseline。刪除只移除該 member records／selected／current validation，修剪 batch links，空批次移除；不可 cascade 刪尚存 partner 的歷史。後者可帶舊 shared 來源但當前合法性由驗證回報。

有已保存成果驗證失效 effects，仍使所有 Solver snapshots stale、合作式取消 running、清兩類 runtime cache；不是改成部分取消。無成果 effects 時沿原模態限制；有效 CAD event 原獨立全失效規則維持。改 selected 只 pending 組合，但候選 Apply 仍按原 input／neighbor baseline 防止舊局部結果被套用。所有可失敗 staging 完成後才設資格屏障，commit 只替換 plain state，listener／Tk 回呼後置；驗證 worker 另有 snapshot guard，不能拿 cache registry 當最新驗證證明。

### D5：候選視窗與雙頁籤

單支圍令以 `SingleSupportSolverDialog` 為互動基準，保留 own request／optimizer，透過局部共用列表／Canvas renderer 或小型 view helper 避免複製工程邏輯；不為此抽象整個 Dialog framework。視覺順序是候選表 → 選中案 Canvas → details → 底部 Run／取消／套用。第一案預選、最多五案、不足照實；明細／圖塊必須同指一案，Run／cache load 不呼叫正式 result callback。Waler UI-specific steel／adjustment／Gap 圖塊來自 pure display data。

結果頁文字草圖（欄寬與色彩可在實作調整，主要結構固定）：

```text
[構件總覽] [計算紀錄]             [結果驗證]
常駐提示：選用方案已變更，請執行結果驗證

構件總覽
構件 | 分區 | 保存方案數 | 目前勾選 | 來源 | 單支狀態
S1   | A    | 3          | 方案3    | #05  | 通過
S2   | A    | 2          | 方案1    | #02  | 通過
S3   | A    | 0          | -        | -    | 未完成
選中構件：歷史方案清單 | 材料圖塊與目前原因
組合摘要：A 區未完成（缺 S3）；已知違規與詳細配對

計算紀錄
批次 | 計算類型 | 時間 | 現存涵蓋 | 目前使用
#02  | A區支撐  | ...  | 10支     | 9支
#05  | 單支S1   | ...  | 1支      | 1支
選中批次：現存構件方案、人工修改標記 | [選用此批方案]
```

Tree row selection 只控制右側查看；checkbox／選用按鈕才改正式 selected map。構件總覽固定列全部 Waler／Strut（RC 標無需鋼配置，不算搜尋缺失），Brace 不新增不存在的 solver plan 類型。可依現行工程分類／分區顯示排序，但不以來源入口把同構件拆成多處。

計算紀錄的現用數從 selected map 與現存 batch links 即時派生；原批次十支刪掉一支後顯示現存九支，不留可恢復被刪構件的完整歷史。人工覆寫後該 plan identity 仍屬原 batch，標人工修改；整批選回指向現在內容，不是原始快照還原。選用整批及單支都是 Application transaction，只 pending 不驗證。

人工 Editor 仍以 draft／Confirm／Cancel 工作。Confirm changed 覆寫該 plan ID，來源改 manual；shared 必要共同單位須能可靠識別並一次更新，不從不同批次猜拼。改未勾方案不使其自動勾，未影響 selected 時不必把無關組合改 pending。原單支 draft 評估可保存為該案 latest validation（有正確 freshness 才可用），不得呼叫 `recalculate_global_solution` 自動重驗組合。no-op 不增加歷史或時間。

### D6：預覽、材料與匯出

Application 提供一份 selected-layout／current-status 投影給 Main renderer、材料統計及 exporters。純 factual 派生（pieces 累加 station、實際 Jack center、current geometry placement、目前有效材料標籤）可為呈現更新，但不執行工程判定，不讓 renderer 因 pending 把資料修成合法。

Excel 保留既有合法性欄位並擴充單支／組合目前狀態與原因，增加成果狀態摘要以列沒有材料的缺失 member。DXF 已知單支 invalid 沿原紅色 `SD_WARNING_INVALID_RESULT`；其他狀態用 `SD_RESULT_VALIDATION_STATUS` 狀態註記，文字明列 pending／組合問題／缺失，不將所有構件假標 invalid。沿既有 `SD_WARNING_CJK`、穩定 anchor／碰撞偏移與重讀數量／文字檢查。全區摘要獨立於構件材料，不給未勾 B 畫材料。圖片在完整圖面輸出保留當前狀態摘要；主／popout 使用同 renderer。

目前 DXF `configured_length != drawing_length` 的硬阻擋須拆開：有限實際布局超長／短缺屬可輸出的工程問題；按實際 station 畫，必要時超出工程端點，不縮放、截斷或以缺料補齊。當前幾何需求與材料總長可分開標註。負 Gap 或材料超出端點不應變成不可解析；零長工程線、非有限資料、未知 owner、沒有有效 WCS transform 仍明確失敗。source-backed／result-only 模式判斷、audit 及原子檔案替換不變。

匯出不觸發結果驗證、不更新 verdict／時間／dirty，不增加工程狀態確認框；只將最新已有狀態輸出。不能把「允許不合法」擴張成允許壞檔案、亂猜座標或重複勾選。

### D7：schema 5、舊檔與結構驗證

本次持久化在 scope，選擇 Project schema 5，Review 版本及 input rows 不變。在 `result` 使用 `format_version:1`，存 `plan_records`、`batches`、`selected_plan_ids`、`current_validation` 及原求解時間。結構檢核與序列化集中 Application contract／Infrastructure adapter，不把 GUI labels 當儲存值。schema 4 舊程式看到 5 會按版本上限拒絕，避免悄悄丟歷史。這是明確的新格式，不以選用 schema 4 欄位隱藏行為差異。

舊檔載入保留既有 row／資料結構檢查；在 hydration 前按舊支援版本讀取，於記憶體轉成新 model：

1. 每個舊 Waler item／Support physical plan 轉成一個 record，保留 actual pieces、可確定的材料尾塊、人工來源與時間缺省。
2. Support item 有 `retained_design_source` 時按下方 v1 專用適配，以同 `set_id` 聚為同一既有批次，不能逐容器各造一批；其次才採可信 global selection identity。沒有明確來源關聯者按原成果來源容器分組，不猜算過幾次、不從 Top 5 數量推出五次計算。
3. 原 visible 每構件唯一則映射 selected；零個則空。舊檔多選保留全部案，以 `legacy_selection_conflicts` 記需使用者決定的候選 IDs，該 member 無有效唯一 selected；schema 5 保存此待解狀態可用獨立型別，不允許 `selected_plan_ids` 多值。明確新選用後移除 conflict。這不放寬新檔 selected map 的唯一性。
4. 舊 verdict 不當目前合法性，latest validation pending；不重跑 evaluator、search、改輸入／排列、寫回原檔或 dirty。若必要完整 actual pieces 根本無法可靠解析，沿舊結構錯誤拒絕，不猜補尾塊。

schema 5 結構 validator 檢查 finite positive pieces、已知種類、唯一 IDs、member owner 存在、batch／selected／conflict 引用及資料內部一致性；不要求歷史 source piles、group、RequiredJoints 與目前工程相同。舊 source snapshot 若只供來源保留，不能進目前 facts，也不保存過時 verdict 史。current validation 的證明語意不符則 pending；型別壞、未知 signature version 或引用損壞則拒絕。最新規則版本變動可解讀但不相符時 pending，不直接將結構判壞。

刪除一 lane 的歷史後，存留 lane 允許 stale shared 來源，但 batch 不得引用已刪 member／plan；當前 shared 問題由驗證報。改名須納入所有新 member_ref、selected、batch display refs、signature 及可確定的 legacy provenance；原 typed R3 拒絕未知引用政策保持，不能全文取代歷史文字。新格式不複製 global provenance 到每支成為多份可寫真相。

#### D7.1：已保存 retained_design_source v1 的讀取適配

此欄位已由 production 寫入，不能假設只有未實作草案。已確認的路徑為 `ProjectResultModel.serialize_result_item`／`deserialize_result_item`；`ProjectService.build_project_payload`／`hydrate_project` 負責 Project 外層交接；`ProjectSerializer.validate` 呼叫 `validate_support_result_contract`，後者依 set 建 cohort，跨容器檢查 shared lanes。讀取 adapter 要保留這些舊格式結構保護，新增 canonical mapping，不呼叫換料同步或 regroup。

1. schema 4 的合法欄位必須是精確 `{format_version: 1, set_id: 非空字串}`，只附於 Support 且有必要 lifecycle。沿現有實際契約，不把 set_id 額外收緊成必須 UUID；bool 版本、未知版本、缺 set、壞型別或未知支撐引用仍拒絕。
2. 先掃描整份 result 的所有容器，按精確 set_id 建來源集合，**不按目前 scope／Zoning 再切批**。同 set 的每個實體布局生成一個 plan record，所有 records 指同一 legacy-import batch；不同 set 即使 members／pieces 一樣仍是不同批次。同一 set 重複同 member、遺失舊格式必要 shared lane、混入其他來源或相矛盾 pieces／Jack facts，仍按原結構保護拒絕，不任取一案或從另一 set 補齊。
3. 從每個來源容器的 `visible AND support_visibility[member]` 保留原 physical 選用；來源／manual 標記、實際排列與可用原時間逐支帶入。跨候選的多選照 D7 的明確 conflict，不代選；跨區 shared 仍是同一批的兩個 physical plans，不複製 lanes、不按目前分區猜 batch。
4. 原 saved 材料問題／verdict 不當作當前判定，latest validation 為 pending；不為取得目前新材料或修復料長而在載入跑 `_sync_material`、`validate_support_layout`、`evaluate_single_support` 或分區搜尋。舊格式自身結構檢查不等於當前工程重驗。
5. schema 5 只保存 normalized records／batch mapping，**不再寫入 `retained_design_source` 欄位**（亦不把整個舊容器包進新 payload）。可保留 legacy set_id→batch 的來源對應，但不能使該舊欄位再成為 runtime grouping 或 shared 合法性的第二份 truth。
6. Project 既有 `support_design_settings` v1 原值往返：form／zone ID、名稱、引用、材料及空值不重編、不猜分組、不變更 schema v1；完成／暫停 Review 中各自的 v1 清冊也獨立保留。不以 Project schema 升 5 自動建立缺省設定、同步兩份清冊或再做匯入交接。

R3 已找到的 fixture 是 Python builders：`SupportDesignMaterialChangesTests.setUp`／`change`、`SupportDesignRegroupingTests.setUp`／`shared`／`prepare`，以及 `SupportDesignRoundtripTests.payload`。應在改舊路徑前以這些現有生成器凍結 schema 4 payload，後續以只讀舊輸入做 adapter 測試；不能在舊 regroup 已移除後呼叫改過的 `prepare`，再宣稱那是舊格式 fixture。本次文件更新不執行生成器、不新增實體測試檔。

### D8：相依工作與規格取代

此提案不修改其他 change。`add-support-design-zones-and-forms` 已實作，以下是本次唯讀查核及明確取代基線，不再以「先／後落地」保留條件式實作：

- `fix-waler-forbidden-point-consistency`：保留小數 forbidden points、不對 canonical signature 或 UI metadata 再 round；原 300 mm 門檻不變。
- 首次單支計算已在主規格／source；在不失去首次資格的前提，移除「選替換容器」的 workflow，改為目前逐構件選用。原 100 候選／最多 5 與 Dialog 局部已勾鄰支搜尋不變。
- `add-support-design-zones-and-forms`：已存在的 D4 表列 paths 必須全部接統一 pending API；換料立即材料 issue 重驗、分區容器拆分、runtime retained source 拼回／整併均要移除，不再新增該來源格式。保留設定清冊、雙入口、左右清單、寬差比較、`resolve_design` 與材料來源 resolver、匯入附加／取代 mapping、Project／Review ownership 不變。v1／legacy **設定編輯模式**繼續分流，**成果政策**統一。
- 工程／CAD／MaterialSpec 的其他入口不得繼續 table-wide reset。根據既有交易模組逐入口接統一 policy，不為此全面重構 ProjectService／Main。

#### R1：archive／sync 與衝突 Requirement 清單

查核時 `openspec list --json` 列 active change 為 **44/44 complete**；原 change 目錄仍存在，archive 無同名目錄，`openspec/specs/support-design-zone-settings/spec.md` 不存在。主規格未含下列上游新增 titles／retained source 契約，故目前**已實作、未 archive、尚未 sync 這批 delta**。三個已存在的主規格標題並不代表上游增補內容已同步。

| Capability | Requirement 精確標題 | 目前位置／本次 delta |
|---|---|---|
| engineering-input-change-impact | 依修改前後的有效相依輸入決定影響 | 主規格已存在，MODIFIED 取代清除與上游 v1 材料例外 |
| partial-result-lifecycle | 所有畫面及輸出使用同一成果狀態 | 主規格已存在，MODIFIED 取代換料立即更新 verdict 的增補 |
| project-schema-compatibility | 部分成果仍須通過來源與完整 shared 結構驗證 | 主規格已存在，MODIFIED 區分 schema 4 retained source 驗證與 schema 5 normalized 模型 |
| support-design-zone-settings | 設定必須以完整草稿一次套用 | 僅已實作 change 的 delta；本次 ADDED 保留草稿交易、取代成果重驗確認 |
| support-design-zone-settings | 材料變更必須同步既有成果 | 僅上游 delta；ADDED 改為有效材料顯示更新＋保留方案／勾選＋pending |
| support-design-zone-settings | 專案模式必須以設定區塊明確分流 | 僅上游 delta；ADDED 保留設定模式，但移除 legacy 成果清除差異 |
| partial-result-lifecycle | 設計分區變更必須保留每個方案的身分與布局 | 僅上游 delta；ADDED 改逐構件歸屬投影，不拆／搬容器或產生 retained source |
| partial-result-lifecycle | 材料同步不得偽造重新計算結論 | 僅上游 delta；ADDED 改 pending，不立即刷新材料 issues／verdict |
| project-schema-compatibility | 設計設定必須完整往返且不得推測舊分組 | 僅上游 delta；ADDED 保留 v1 原值，結果格式獨立升 5 |
| project-schema-compatibility | 缺設定區塊的專案必須保留 legacy 編輯模式 | 僅上游 delta；ADDED 保留缺省／UI 模式，移除 legacy 清成果政策 |
| project-schema-compatibility | 材料問題與分區保留狀態不得被當成檔案毀損 | 僅上游 delta；ADDED 接受 schema 4 v1 retained source，轉成新批次，不繼續保存舊容器 |

所有對應 delta 均附 Reason／Migration，原 scenario 名稱保留並更新預期。未同步的新增條款不能虛寫為 MODIFIED 不存在的主規格；本次用 ADDED 對當前實際基線建立替代契約。日後文件整合必須採用本 change 的目標行為，不能再用上游舊 policy 覆蓋它；這次不執行 sync／archive。

#### R2：已實作路徑與只讀／寫入邊界

具體成果 mutation paths 見 D4 表；序列化 `project_results.py:ProjectResultModel.serialize_result_item` 寫欄位，`deserialize_result_item` 讀回。`support_result_contract.py:validate_support_result_contract` 以 `set_id` 聚 cohort，檢查版本／欄位、重複支撐、shared 完整 lanes／ordered pieces／local Jack centers；`project_persistence.py:ProjectSerializer.validate` 是其保存／載入檢查入口，`project_service.py:ProjectService.hydrate_project` 建正式模型。這些 v1 讀取能力保留於 legacy adapter，schema 5 的新寫入／runtime 路徑全部不用 retained source。

#### R3：已保存資料與 fixture 證據

唯讀掃描 workspace 的 171 個 JSON（排除 .git／.venv／工具快取／build／dist）未找到實際以 JSON key 保存的 `support_design_settings` 或 `retained_design_source`；`tmp` 的 status／hash metadata 只是文字提及，不是 Project。這不證明使用者其他位置沒有已存專案。

現有 `test_support_design_roundtrip.py` 明確以 ProjectService 建 schema 4 payload，包含 v1 設定、材料 invalid 多版本、跨區 shared 四個容器／兩個獨立 set；`test_support_design_regrouping.py:test_metadata_round_trip_is_complete_and_unknown_version_fails` 證明 retained source round-trip，並測未知版本拒絕。故 **程式已能寫出，Python fixture 已存在，此類舊檔確實可能存在**，必須支援，而不能因沒有 tracked JSON 就省略適配。回歸使用上述生成器於 task 1.0 凍結的輸入，見 8.6～8.8。

### D9：驗證證據與實作完成條件

已查現有測試：`test_waler_global_apply` 明確期待 Top 5 全加入、重跑覆蓋及 RC cleanup；`test_engineering_result_changes` 期待刪 changed／shared layouts；這些是本次明確取代的舊行為，應改成保留與 pending 的正式 scenario，保留原隔離及 failure assertions。`test_single_support_dialog` 已有真 Tk 候選切換不提交的基準，可擴充圍令對照；不是只憑 UI 名稱宣稱一致。

以兩種先後序列得到同一 selected mapping 的案例，驗證當前合法性一致；驗證 scope 不依 batch／容器。以 evaluator spy 保證勾選／輸入編輯／匯出／載入不呼叫全驗，以採用事件 spy 保證每事件只自動一次。500 等號、499.9、跨 local regions、多 Jack、shared physical lanes、B 未勾不 bridge 及真正刪 B 後新鄰接均有測試。

## Architecture Alignment

沿用 `Presentation → Application → Domain／Algorithms`。正式 Project input 仍由 `ProjectDataModel` 擁有；正式歷史／選用／latest validation 仍由 `ProjectResultModel` 擁有。Application 負責 snapshot、context 建立、驗證及 staged transactions。Algorithms／Domain 提供既有純工程 predicate，不讀 UI、檔案或 Project raw rows；Infrastructure 只驗結構／寫檔／輸出既有投影。沒有 Domain→Infrastructure／UI，也沒有獨立 UI 判斷 Jack 間距。

新增 model contract 與 workflow 決策，但不修改架構依賴方向。staged outcome 是短期副本，不是第二份真相。原 input 編輯 draft、ACK unresolved、projection stale 及 commit 後 refresh failure 規則保持。

## 風險與取捨

- **歷史增加使驗證較久** → 只於兩個已確認觸發執行，採 background snapshot／progress，避免 UI freeze；不以省時跳過未勾歷史或降低工程檢查。
- **目前共用 evaluator 帶尾端修補副作用** → D3 固定 actual pieces 回歸；必要 pure extraction 限同規則，不改搜尋公式。
- **錯把合法性待更新當損壞** → D7 結構／工程分離；同時保留 NaN、壞引用及未知版本拒絕。
- **人工覆寫使批次不再是原始快照** → 明確 manual 標記，整批選用指向目前內容，不承諾撤回人工修改。
- **一支缺值阻擋所有狀態** → 專用 validator 逐範圍回報，搜尋／Editor gate 不放寬；不確定相依範圍不得發通過。
- **已實作設定成果旁路未完全移除而恢復舊清除／重驗／拆分** → 依 D4、D8 的實際 paths 與 tasks 4.6～4.8／10.2 逐入口驗證取代完成；這次不更動該 change。

## 相容導入與回復

先落地資料／結構及驗證核心，再接採用／編輯／UI／輸出，最後整體回歸；中間 adapter 不另存第二份正式狀態。新程式可開相容舊檔，只有明確保存寫 schema 5；原檔／`.bak` 保護沿現有 persistence。舊程式不能讀 schema 5，回復舊版應使用升版前原檔／備份；不提供會丟歷史的自動降版工具。實作完成並驗證後才更新長期文件與同步 deltas。本次只產出提案，不執行上述程式修改。

## 尚待事項

沒有未決產品行為或工程門檻。具體欄寬、色彩、typed class 命名及是否局部共用 Canvas helper 屬實作選擇，不得改動雙頁籤、候選互動或觸發矩陣。
